#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <cstdint>
#include <cstdlib>
#include <algorithm>
#include <cctype>
#include <csetjmp>
#include <filesystem>
#include <jpeglib.h>

using Bytes = std::vector<uint8_t>;

enum class Status {
    Ok,
    InputError,
    OutputError,
    NotJpeg,
    TooLarge,
    NoData
};

static std::string utf8Path(const std::filesystem::path& p) {
    const std::u8string s = p.u8string();
    return std::string(reinterpret_cast<const char*>(s.data()), s.size());
}

static std::string absolutePath(const std::string& p) {
    return utf8Path(std::filesystem::path(p).filename());
}

static std::string trim(const std::string& s) {
    size_t a = s.find_first_not_of(" \t\r\n");
    if (a == std::string::npos) return "";
    size_t b = s.find_last_not_of(" \t\r\n");
    return s.substr(a, b - a + 1);
}

static std::string toLower(std::string s) {
    for (char& c : s) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return s;
}

static void scanDirectory(const std::filesystem::path& dir,
                          const std::vector<std::string>& exts,
                          std::vector<std::filesystem::path>& out) {
    namespace fs = std::filesystem;
    std::error_code ec;
    fs::directory_iterator it(dir, fs::directory_options::skip_permission_denied, ec);
    const fs::directory_iterator end;
    while (!ec && it != end) {
        const fs::directory_entry& entry = *it;
        const fs::path p = entry.path();
        if (entry.is_directory(ec)) {
            if (ec) {
                ec.clear();
            } else {
                const std::string name = p.filename().string();
                if (!name.empty() && name[0] != '.')  // skip hidden directories
                    scanDirectory(p, exts, out);
            }
        } else if (entry.is_regular_file(ec)) {
            if (ec) {
                ec.clear();
            } else {
                const std::string ext = toLower(p.extension().string());
                for (const std::string& want : exts)
                    if (ext == want) { out.push_back(p); break; }
            }
        }
        it.increment(ec);
    }
}

static std::vector<std::string> findFiles(const std::vector<std::string>& exts) {
    namespace fs = std::filesystem;
    std::error_code ec;
    const fs::path root = fs::current_path(ec);
    std::vector<fs::path> found;
    if (!ec) scanDirectory(root, exts, found);
    std::sort(found.begin(), found.end());

    std::vector<std::string> result;
    result.reserve(found.size());
    for (const fs::path& p : found) {
        fs::path rel = fs::relative(p, root, ec);
        if (ec) { ec.clear(); rel = p; }
        result.push_back(rel.generic_string());
    }
    return result;
}

static std::string pickFile(const std::string& what, const std::vector<std::string>& exts) {
    const std::vector<std::string> files = findFiles(exts);
    std::cout << "\nAvailable " << what << " files:\n";
    if (files.empty()) {
        std::cout << "  (none found in the current directory tree)\n";
    } else {
        for (size_t i = 0; i < files.size(); ++i)
            std::cout << "  " << (i + 1) << ". " << files[i] << "\n";
    }
    std::cout << "  0. Enter path manually\n";

    while (true) {
        std::cout << "Select (0-" << files.size() << "): ";
        std::string line;
        if (!std::getline(std::cin, line)) return "";
        line = trim(line);
        if (line == "0") {
            std::cout << "Path: ";
            if (!std::getline(std::cin, line)) return "";
            return trim(line);
        }
        char* end = nullptr;
        const long n = std::strtol(line.c_str(), &end, 10);
        if (end != line.c_str() && *end == '\0' && n >= 1 && n <= static_cast<long>(files.size()))
            return files[static_cast<size_t>(n) - 1];
        std::cout << "Invalid selection, please try again.\n";
    }
}

static std::string askOutput(const std::string& defaultName) {
    std::cout << "Output file (default: " << defaultName << "): ";
    std::string s;
    if (!std::getline(std::cin, s)) return "";
    s = trim(s);
    if (s.empty()) s = defaultName;
    return s;
}

static bool readFileBytes(const std::string& name, Bytes& out) {
    std::ifstream f(name, std::ios::binary);
    if (!f) return false;
    f.seekg(0, std::ios::end);
    std::streamsize sz = f.tellg();
    f.seekg(0, std::ios::beg);
    if (sz < 0) return false;
    out.resize(size_t(sz));
    if (sz > 0) f.read(reinterpret_cast<char*>(out.data()), sz);
    return bool(f) || f.eof();
}

static bool writeFileBytes(const std::string& name, const Bytes& data) {
    std::ofstream f(name, std::ios::binary);
    if (!f) return false;
    if (!data.empty()) f.write(reinterpret_cast<const char*>(data.data()), std::streamsize(data.size()));
    return bool(f);
}

struct ErrorMgr {
    jpeg_error_mgr pub;
    jmp_buf jump;
};

static void errorExit(j_common_ptr cinfo) {
    ErrorMgr* err = reinterpret_cast<ErrorMgr*>(cinfo->err);
    char msg[JMSG_LENGTH_MAX];
    (*cinfo->err->format_message)(cinfo, msg);
    std::cerr << "JPEG error: " << msg << "\n";
    longjmp(err->jump, 1);
}

static inline int coeffBit(JCOEF c) {
    int v = int(c);
    return (v < 0 ? -v : v) & 1;
}

static inline JCOEF setCoeffBit(JCOEF c, int bit) {
    int v = int(c);
    int sign = (v < 0) ? -1 : 1;
    int mag = (v < 0) ? -v : v;
    mag = (mag & ~1) | bit;
    return static_cast<JCOEF>(sign * mag);
}

static size_t coefficientCapacity(j_decompress_ptr cinfo) {
    size_t blocks = 0;
    for (int ci = 0; ci < cinfo->num_components; ++ci) {
        const jpeg_component_info* comp = &cinfo->comp_info[ci];
        blocks += size_t(comp->width_in_blocks) * size_t(comp->height_in_blocks);
    }
    return blocks * (DCTSIZE2 - 1);
}

static bool embedBits(j_decompress_ptr cinfo, jvirt_barray_ptr* coefs, const Bytes& payload) {
    const size_t totalBits = payload.size() * 8;
    size_t bitIndex = 0;

    for (int ci = 0; ci < cinfo->num_components && bitIndex < totalBits; ++ci) {
        jpeg_component_info* comp = &cinfo->comp_info[ci];
        for (JDIMENSION by = 0; by < comp->height_in_blocks && bitIndex < totalBits; ++by) {
            JBLOCKARRAY row = (cinfo->mem->access_virt_barray)(
                reinterpret_cast<j_common_ptr>(cinfo), coefs[ci], by, 1, TRUE);
            for (JDIMENSION bx = 0; bx < comp->width_in_blocks && bitIndex < totalBits; ++bx) {
                JCOEFPTR block = row[0][bx];
                for (int k = 1; k < DCTSIZE2 && bitIndex < totalBits; ++k) {
                    JCOEF& c = block[k];
                    const int bit = (payload[bitIndex >> 3] >> (7 - (bitIndex & 7))) & 1;
                    c = setCoeffBit(c, bit);
                    ++bitIndex;
                }
            }
        }
    }
    return bitIndex == totalBits;
}

static Status saveStego(const Bytes& cover, const Bytes& payload, Bytes& output) {
    if (cover.empty()) {
        std::cout << "Error: cover JPEG file is empty.\n";
        return Status::InputError;
    }

    jpeg_decompress_struct cinfo;
    ErrorMgr jerr;
    cinfo.err = jpeg_std_error(&jerr.pub);
    jerr.pub.error_exit = errorExit;

    if (setjmp(jerr.jump)) {
        jpeg_destroy_decompress(&cinfo);
        return Status::NotJpeg;
    }

    jpeg_create_decompress(&cinfo);
    jpeg_mem_src(&cinfo, cover.data(), static_cast<unsigned long>(cover.size()));
    jpeg_read_header(&cinfo, TRUE);

    jvirt_barray_ptr* coefs = jpeg_read_coefficients(&cinfo);

    const size_t capacity = coefficientCapacity(&cinfo);
    if (payload.size() > capacity / 8) {
        jpeg_destroy_decompress(&cinfo);
        std::cout << "Error: message does not fit into this image.\n"
                  << "       message with header: " << payload.size() << " bytes\n"
                  << "       image capacity:       " << capacity / 8 << " bytes\n";
        return Status::TooLarge;
    }

    if (!embedBits(&cinfo, coefs, payload)) {
        jpeg_destroy_decompress(&cinfo);
        return Status::TooLarge;
    }

    jpeg_compress_struct cout_info;
    ErrorMgr jerr2;
    cout_info.err = jpeg_std_error(&jerr2.pub);
    jerr2.pub.error_exit = errorExit;

    if (setjmp(jerr2.jump)) {
        jpeg_destroy_compress(&cout_info);
        jpeg_destroy_decompress(&cinfo);
        return Status::NotJpeg;
    }

    jpeg_create_compress(&cout_info);

    unsigned char* outBuf = nullptr;
    unsigned long outSize = 0;
    jpeg_mem_dest(&cout_info, &outBuf, &outSize);

    jpeg_copy_critical_parameters(&cinfo, &cout_info);
    cout_info.optimize_coding = TRUE;

    jpeg_write_coefficients(&cout_info, coefs);
    jpeg_finish_compress(&cout_info);

    output.assign(outBuf, outBuf + outSize);
    free(outBuf);

    jpeg_destroy_compress(&cout_info);

    jpeg_finish_decompress(&cinfo);
    jpeg_destroy_decompress(&cinfo);

    return Status::Ok;
}

static const uint32_t kMagic = 0x53544547u;

static bool decodeMessage(j_decompress_ptr cinfo, jvirt_barray_ptr* coefs, Bytes& message) {
    const size_t capacity = coefficientCapacity(cinfo);

    uint32_t field = 0;
    int fieldBits = 0;
    bool haveMagic = false;
    bool haveLen = false;
    uint32_t msgLen = 0;
    int curByte = 0;
    int curBits = 0;

    for (int ci = 0; ci < cinfo->num_components; ++ci) {
        jpeg_component_info* comp = &cinfo->comp_info[ci];
        for (JDIMENSION by = 0; by < comp->height_in_blocks; ++by) {
            JBLOCKARRAY row = (cinfo->mem->access_virt_barray)(
                reinterpret_cast<j_common_ptr>(cinfo), coefs[ci], by, 1, FALSE);
            for (JDIMENSION bx = 0; bx < comp->width_in_blocks; ++bx) {
                const JCOEFPTR block = row[0][bx];
                for (int k = 1; k < DCTSIZE2; ++k) {
                    const int bit = coeffBit(block[k]);

                    if (!haveMagic) {
                        field = (field << 1) | uint32_t(bit);
                        if (++fieldBits == 32) {
                            if (field != kMagic) return false;
                            haveMagic = true;
                            field = 0;
                            fieldBits = 0;
                        }
                    } else if (!haveLen) {
                        msgLen = (msgLen << 1) | uint32_t(bit);
                        if (++fieldBits == 32) {
                            haveLen = true;
                            const size_t maxLen = 100u * 1024u * 1024u;
                            if (msgLen > maxLen || size_t(msgLen) * 8 + 64 > capacity)
                                return false;
                            message.reserve(msgLen);
                            if (msgLen == 0) return true;
                        }
                    } else {
                        curByte = (curByte << 1) | bit;
                        if (++curBits == 8) {
                            message.push_back(static_cast<uint8_t>(curByte));
                            curByte = 0;
                            curBits = 0;
                            if (message.size() >= msgLen) return true;
                        }
                    }
                }
            }
        }
    }

    return haveLen && message.size() >= msgLen;
}

static Status extractRaw(const Bytes& stego, Bytes& message) {
    if (stego.empty()) return Status::InputError;

    jpeg_decompress_struct cinfo;
    ErrorMgr jerr;
    cinfo.err = jpeg_std_error(&jerr.pub);
    jerr.pub.error_exit = errorExit;

    if (setjmp(jerr.jump)) {
        jpeg_destroy_decompress(&cinfo);
        return Status::NotJpeg;
    }

    jpeg_create_decompress(&cinfo);
    jpeg_mem_src(&cinfo, stego.data(), static_cast<unsigned long>(stego.size()));
    jpeg_read_header(&cinfo, TRUE);

    jvirt_barray_ptr* coefs = jpeg_read_coefficients(&cinfo);
    const bool ok = decodeMessage(&cinfo, coefs, message);

    jpeg_finish_decompress(&cinfo);
    jpeg_destroy_decompress(&cinfo);

    return ok ? Status::Ok : Status::NoData;
}

static Status hideMessage(const std::string& coverPath, const std::string& msgPath,
                          const std::string& outPath) {
    Bytes cover;
    if (!readFileBytes(coverPath, cover)) {
        std::cout << "Error: cannot open cover JPEG file \"" << absolutePath(coverPath) << "\".\n";
        return Status::InputError;
    }

    Bytes msg;
    if (!readFileBytes(msgPath, msg)) {
        std::cout << "Error: cannot open message file \"" << absolutePath(msgPath) << "\".\n";
        return Status::InputError;
    }

    if (msg.size() > 0xFFFFFFFFu) {
        std::cout << "Error: message file is too large (more than 4 GiB).\n";
        return Status::InputError;
    }

    const uint32_t len = static_cast<uint32_t>(msg.size());
    Bytes payload;
    payload.reserve(8 + msg.size());
    payload.push_back(uint8_t((kMagic >> 24) & 0xFF));
    payload.push_back(uint8_t((kMagic >> 16) & 0xFF));
    payload.push_back(uint8_t((kMagic >> 8) & 0xFF));
    payload.push_back(uint8_t(kMagic & 0xFF));
    payload.push_back(uint8_t((len >> 24) & 0xFF));
    payload.push_back(uint8_t((len >> 16) & 0xFF));
    payload.push_back(uint8_t((len >> 8) & 0xFF));
    payload.push_back(uint8_t(len & 0xFF));
    payload.insert(payload.end(), msg.begin(), msg.end());

    Bytes out;
    const Status st = saveStego(cover, payload, out);
    if (st != Status::Ok) return st;

    if (!writeFileBytes(outPath, out)) {
        std::cout << "Error: cannot write stego file \"" << absolutePath(outPath) << "\".\n";
        return Status::OutputError;
    }

    return Status::Ok;
}

static Status extractMessage(const std::string& stegoPath, const std::string& outPath) {
    Bytes stego;
    if (!readFileBytes(stegoPath, stego)) {
        std::cout << "Error: cannot open stego JPEG file \"" << absolutePath(stegoPath) << "\".\n";
        return Status::InputError;
    }
    if (stego.empty()) {
        std::cout << "Error: stego JPEG file is empty.\n";
        return Status::InputError;
    }

    Bytes msg;
    const Status st = extractRaw(stego, msg);
    if (st != Status::Ok) return st;

    if (!writeFileBytes(outPath, msg)) {
        std::cout << "Error: cannot write message file \"" << absolutePath(outPath) << "\".\n";
        return Status::OutputError;
    }

    return Status::Ok;
}

int main() {
    std::cout << "=== JPEG DCT Steganography ===\n";

    while (true) {
        std::cout << "\n=== Menu ===\n";
        std::cout << "1 - Hide message in JPEG\n";
        std::cout << "2 - Extract message from JPEG\n";
        std::cout << "0 - Exit\n";
        std::cout << "Select option (0-2): ";

        std::string mode;
        if (!std::getline(std::cin, mode)) break;
        mode = trim(mode);

        if (mode == "0") break;

        if (mode == "1") {
            const std::string cover = pickFile("cover JPEG (.jpg / .jpeg)", {".jpg", ".jpeg"});
            if (cover.empty()) { std::cout << "Canceled.\n"; continue; }

            const std::string msg = pickFile("message text (.txt)", {".txt"});
            if (msg.empty()) { std::cout << "Canceled.\n"; continue; }

            const std::string out = askOutput("out.jpg");

            const Status st = hideMessage(cover, msg, out);
            if (st == Status::Ok)
                std::cout << "Message hidden, saved to " << absolutePath(out) << "\n";
            else if (st == Status::NotJpeg)
                std::cout << "Error: cover file is not a valid JPEG.\n";
            continue;
        }

        if (mode == "2") {
            const std::string stego = pickFile("stego JPEG (.jpg / .jpeg)", {".jpg", ".jpeg"});
            if (stego.empty()) { std::cout << "Canceled.\n"; continue; }

            const std::string out = askOutput("out.txt");

            const Status st = extractMessage(stego, out);
            if (st == Status::Ok)
                std::cout << "Extracted, saved to " << absolutePath(out) << "\n";
            else if (st == Status::NoData)
                std::cout << "Error: no hidden message found (or the JPEG was re-compressed).\n";
            else if (st == Status::NotJpeg)
                std::cout << "Error: file is not a valid JPEG.\n";
            continue;
        }

        std::cout << "Invalid selection.\n";
    }

    return 0;
}
