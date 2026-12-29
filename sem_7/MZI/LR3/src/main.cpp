#include <algorithm>
#include <cctype>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <locale>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

#include "rabin.hpp"
#include "blocking.hpp"
#include "bigint.hpp"

namespace fs = std::filesystem;

#ifdef _WIN32
static void print(const std::string& s) {
    HANDLE h = GetStdHandle(STD_OUTPUT_HANDLE);
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), NULL, 0);
    std::wstring w((size_t)n, 0);
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &w[0], n);
    DWORD written;
    if (!WriteConsoleW(h, w.c_str(), n, &written, NULL))
        std::cout << s;
}
static void printErr(const std::string& s) {
    HANDLE h = GetStdHandle(STD_ERROR_HANDLE);
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), NULL, 0);
    std::wstring w((size_t)n, 0);
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &w[0], n);
    DWORD written;
    if (!WriteConsoleW(h, w.c_str(), n, &written, NULL))
        std::cerr << s;
}
#else
static void print(const std::string& s) { std::cout << s; }
static void printErr(const std::string& s) { std::cerr << s; }
#endif

static std::vector<unsigned char> readFileBytes(const std::string& path) {
    std::ifstream f(path, std::ios::binary);
    if (!f) { printErr("Ошибка: не удалось открыть файл: " + path + "\n"); exit(1); }
    std::vector<unsigned char> data((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    return data;
}

static void writeFileBytes(const std::string& path, const std::vector<unsigned char>& data) {
    std::ofstream f(path, std::ios::binary);
    if (!f) { printErr("Ошибка: не удалось записать файл: " + path + "\n"); exit(1); }
    f.write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
}

static bool iext(const std::string& name, const std::string& ext) {
    if (name.size() <= ext.size()) return false;
    size_t p = name.size() - ext.size();
    for (size_t i = 0; i < ext.size(); i++) {
        if (tolower((unsigned char)name[p + i]) != tolower((unsigned char)ext[i])) return false;
    }
    return true;
}

static int numInName(const std::string& name, const std::string& prefix, const std::string& suffix) {
    if (name.size() <= prefix.size() + suffix.size()) return 0;
    if (name.compare(0, prefix.size(), prefix) != 0) return 0;
    if (name.compare(name.size() - suffix.size(), suffix.size(), suffix) != 0) return 0;
    std::string mid = name.substr(prefix.size(), name.size() - prefix.size() - suffix.size());
    if (mid.empty()) return 0;
    for (char c : mid) if (!isdigit((unsigned char)c)) return 0;
    try { return std::stoi(mid); } catch (...) { return 0; }
}

static std::string selectInputFile() {
    std::vector<fs::path> inputs;
    for (const auto& e : fs::directory_iterator(fs::current_path())) {
        if (!e.is_regular_file()) continue;
        std::string name = e.path().filename().string();
        if (iext(name, ".txt") && name.compare(0, 3, "dec") != 0 && name != "CMakeLists.txt")
            inputs.push_back(e.path());
    }
    if (inputs.empty()) {
        printErr("В текущей папке не найдено текстовых файлов (.txt)\n");
        exit(1);
    }
    print("\nДоступные текстовые файлы:\n");
    for (size_t i = 0; i < inputs.size(); i++)
        print("  " + std::to_string(i + 1) + ") " + inputs[i].filename().string() + "\n");
    print("Ваш выбор: ");
    int sel;
    std::cin >> sel;
    std::cin.ignore();
    if (sel < 1 || (size_t)sel > inputs.size()) { printErr("Некорректный номер\n"); exit(1); }
    return inputs[(size_t)(sel - 1)].string();
}

static void nextOutputNames(std::string& encPath, std::string& decPath) {
    int nextNum = 1;
    for (const auto& e : fs::directory_iterator(fs::current_path())) {
        std::string name = e.path().filename().string();
        nextNum = std::max(nextNum, numInName(name, "enc", ".bin") + 1);
        nextNum = std::max(nextNum, numInName(name, "dec", ".txt") + 1);
    }
    encPath = "enc" + std::to_string(nextNum) + ".bin";
    decPath = "dec" + std::to_string(nextNum) + ".txt";
}

static void writeCipherBin(const std::string& path, const BigInt& n, const std::vector<BigInt>& cipher,
                           uint64_t plain_size) {
    std::ofstream f(path, std::ios::binary);
    if (!f) { printErr("Ошибка записи: " + path + "\n"); exit(1); }
    auto bn = n.to_bytes_be();
    uint32_t ln = (uint32_t)bn.size();
    f.write(reinterpret_cast<const char*>(&ln), 4);
    f.write(reinterpret_cast<const char*>(bn.data()), (std::streamsize)bn.size());
    uint32_t cnt = (uint32_t)cipher.size();
    f.write(reinterpret_cast<const char*>(&cnt), 4);
    f.write(reinterpret_cast<const char*>(&plain_size), 8);
    for (const auto& c : cipher) {
        auto bc = c.to_bytes_be();
        uint32_t lc = (uint32_t)bc.size();
        f.write(reinterpret_cast<const char*>(&lc), 4);
        f.write(reinterpret_cast<const char*>(bc.data()), (std::streamsize)bc.size());
    }
}

static void readCipherBin(const std::string& path, BigInt& n, std::vector<BigInt>& cipher,
                          uint64_t& plain_size) {
    std::ifstream f(path, std::ios::binary);
    if (!f) { printErr("Ошибка чтения: " + path + "\n"); exit(1); }
    uint32_t ln = 0; f.read(reinterpret_cast<char*>(&ln), 4);
    std::vector<unsigned char> bn((size_t)ln, 0);
    if (ln) f.read(reinterpret_cast<char*>(bn.data()), (std::streamsize)ln);
    n = BigInt(bn);
    uint32_t cnt = 0; f.read(reinterpret_cast<char*>(&cnt), 4);
    plain_size = 0; f.read(reinterpret_cast<char*>(&plain_size), 8);
    cipher.clear();
    for (uint32_t i = 0; i < cnt; ++i) {
        uint32_t lc = 0; f.read(reinterpret_cast<char*>(&lc), 4);
        std::vector<unsigned char> bc((size_t)lc, 0);
        if (lc) f.read(reinterpret_cast<char*>(bc.data()), (std::streamsize)lc);
        cipher.push_back(BigInt(bc));
    }
}

static std::string bigint_to_hex(const BigInt& x) {
    auto b = x.to_bytes_be();
    std::string s;
    const char* hex = "0123456789ABCDEF";
    for (unsigned char c : b) {
        s.push_back(hex[(c >> 4) & 0x0F]);
        s.push_back(hex[c & 0x0F]);
    }
    if (s.empty()) s = "00";
    return s;
}

int main() {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
#endif
    // избегаем проблем с локалью на MinGW
    // std::locale::global(std::locale("Russian"));
    print("=== Лабораторная работа №3. Криптосистема Рабина ===\n\n");
    int bits = 256;
    print("Битность ключей (256 или 512) [256]: ");
    std::string sbits;
    std::getline(std::cin, sbits);
    if (!sbits.empty()) {
        try {
            bits = std::stoi(sbits);
            if (bits < 64 || bits > 1024) bits = 256;
        } catch (...) { bits = 256; }
    }
    RabinKeyPair kp = generate_keys(bits, 0);
    print("\n--- Ключи ---\n");
    print("p = 0x" + bigint_to_hex(kp.p) + "\n");
    print("q = 0x" + bigint_to_hex(kp.q) + "\n");
    print("n = 0x" + bigint_to_hex(kp.n) + " (открытый)\n\n");
    std::string inPath = selectInputFile();
    print("Выбран файл: " + std::string(fs::path(inPath).filename().string()) + "\n");
    std::string encPath, decPath;
    nextOutputNames(encPath, decPath);
    print("Зашифрованный: " + encPath + "\n");
    print("Расшифрованный: " + decPath + "\n\n");
    auto plain = readFileBytes(inPath);
    print("Блоков шифрования:\n");
    auto cipher = encrypt_bytes(plain, kp.n, 0xFF, &std::cout);
    print("Всего блоков: " + std::to_string(cipher.size()) + "\n");
    writeCipherBin(encPath, kp.n, cipher, (uint64_t)plain.size());
    print("\nЗашифрованный файл записан: " + encPath + "\n\n");

    BigInt n2; std::vector<BigInt> cipher2; uint64_t plain_size = 0;
    readCipherBin(encPath, n2, cipher2, plain_size);
    print("--- Дешифрование ---\n");
    print("Блоков прочитано: " + std::to_string(cipher2.size()) + "\n");
    std::vector<unsigned char> dec = decrypt_bytes(cipher2, kp.p, kp.q, 0xFF, &std::cout);
    // обрезать нулевой padding последнего блока
    if (dec.size() > plain_size) dec.resize((size_t)plain_size);
    writeFileBytes(decPath, dec);
    print("Расшифрованный файл записан: " + decPath + "\n\n");
    bool ok = (dec.size() == plain.size());
    if (ok) {
        for (size_t i = 0; i < plain.size(); ++i) {
            if (plain[i] != dec[i]) { ok = false; break; }
        }
    }
    print("Исходный: " + std::to_string(plain.size()) + " байт\n");
    print("Расшифрованный: " + std::to_string(dec.size()) + " байт\n");
    print(ok ? "Проверка: расшифрованный файл полностью совпал с исходным.\n" : "ВНИМАНИЕ: расшифрованный файл НЕ совпал с исходным.\n");
    return ok ? 0 : 1;
}

