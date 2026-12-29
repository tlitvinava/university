#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <cstdint>
#include <random>
#include <chrono>

#include "mceliece.h"

using u8 = uint8_t;
using u32 = uint32_t;

static std::vector<u8> read_file_bytes(const std::string& name) {
    std::ifstream f(name, std::ios::binary);
    if (!f) return {};
    f.seekg(0, std::ios::end);
    std::streamsize sz = f.tellg();
    f.seekg(0, std::ios::beg);
    std::vector<u8> data(sz);
    if (sz > 0) f.read(reinterpret_cast<char*>(data.data()), sz);
    return data;
}

static void write_file_bytes(const std::string& name, const std::vector<u8>& data) {
    std::ofstream f(name, std::ios::binary);
    if (!data.empty())
        f.write(reinterpret_cast<const char*>(data.data()), data.size());
}

static std::string trim(const std::string& s) {
    size_t a = s.find_first_not_of(" \t\r\n");
    if (a == std::string::npos) return "";
    size_t b = s.find_last_not_of(" \t\r\n");
    return s.substr(a, b - a + 1);
}

int main() {
    std::cout << "McEliece cryptosystem (Hamming code 7,4,3)\n";
    std::cout << "Generating keys...\n";

    std::random_device rd;
    std::mt19937 gen(rd() ^ (u32)std::chrono::steady_clock::now().time_since_epoch().count());

    mceliece::McElieceKey key = mceliece::generate_key(gen);

    std::cout << "Public key G1 (4 x 7):\n";
    for (int i = 0; i < mceliece::K; ++i) {
        std::cout << "  ";
        for (int j = 0; j < mceliece::N; ++j) std::cout << int(key.G1.at(i, j));
        std::cout << "\n";
    }

    while (true) {
        std::cout << "\n=== Menu ===\n";
        std::cout << "1 - Encrypt file\n";
        std::cout << "2 - Decrypt file\n";
        std::cout << "0 - Exit\n";
        std::cout << "Select operation (0-2): ";

        std::string mode;
        std::getline(std::cin, mode);
        mode = trim(mode);

        if (mode == "0") break;
        if (mode != "1" && mode != "2") {
            std::cout << "Invalid selection.\n";
            continue;
        }

        std::cout << "Input file name: ";
        std::string in_name;
        std::getline(std::cin, in_name);
        in_name = trim(in_name);

        std::cout << "Output file name: ";
        std::string out_name;
        std::getline(std::cin, out_name);
        out_name = trim(out_name);

        std::vector<u8> data = read_file_bytes(in_name);
        if (data.empty()) {
            std::cout << "Error: file is empty or not found.\n";
            continue;
        }

        std::vector<u8> result;
        if (mode == "1") {
            result = mceliece::encrypt_file(data, key);
            std::cout << "Encrypted. Ciphertext size: " << result.size() << " bytes\n";
        } else {
            result = mceliece::decrypt_file(data, key);
            if (result.empty()) {
                std::cout << "Error: decryption failed.\n";
                continue;
            }
            std::cout << "Decrypted. Plaintext size: " << result.size() << " bytes\n";
        }

        write_file_bytes(out_name, result);
        std::cout << "Result saved to " << out_name << "\n";
    }

    return 0;
}
