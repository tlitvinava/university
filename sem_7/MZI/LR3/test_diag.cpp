// Диагностика пошагово: где зависает
#include <chrono>
#include <iostream>

#include "bigint.hpp"
#include "utils.hpp"
#include "rabin.hpp"
#include "blocking.hpp"

template <typename F>
static void step(const char* name, F fn) {
    auto t0 = std::chrono::steady_clock::now();
    fn();
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count();
    std::cout << name << " ... ok (" << ms << " ms)" << std::endl;
}

int main() {
    std::cout << "[1] BigInt test\n";
    BigInt a(123456789012345678ULL), b(987654321ULL);
    std::cout << "  a=" << a.to_string() << " b=" << b.to_string() << "\n";
    std::cout << "  a*b=" << (a*b).to_string() << "\n";
    std::cout << "  a%b=" << (a%b).to_string() << "\n";
    BigInt c(10), d(3);
    std::cout << "  (d-c)=" << (d-c).to_string() << " (negative expected -7)\n";
    std::cout << "  mod(c-d, 7)=" << BigInt::mod(c-d, BigInt(7)).to_string() << " (expected 4)\n";

    std::cout << "[2] extended_gcd\n";
    BigInt x, y;
    extended_gcd(BigInt(7), BigInt(11), x, y);
    std::cout << "  7*x+11*y: x=" << x.to_string() << " y=" << y.to_string() << "\n";

    std::cout << "[3] is_prime small\n";
    std::cout << "  7 prime? " << is_prime_mr(BigInt(7), 5) << "\n";
    std::cout << "  77 prime? " << is_prime_mr(BigInt(77), 5) << "\n";

    std::cout << "[4] generate 64-bit prime\n";
    step("gen64", []() {
        BigInt p = generate_prime_mod3(64, 42);
        std::cout << "  p=" << p.to_string() << " p%4=" << (p%BigInt(4)).to_string() << "\n";
    });

    std::cout << "[5] generate 128-bit prime\n";
    step("gen128", []() {
        BigInt p = generate_prime_mod3(128, 42);
        std::cout << "  bits=" << p.bit_length() << "\n";
    });

    std::cout << "[6] Rabin example p=7 q=11 m=20\n";
    BigInt c20 = encrypt_block(BigInt(20), BigInt(77));
    std::cout << "  c=" << c20.to_string() << " (expected 15)\n";
    auto roots = decrypt_block_roots(BigInt(15), BigInt(7), BigInt(11));
    std::cout << "  roots:";
    for (auto& r : roots) std::cout << " " << r.to_string();
    std::cout << "\n";

    std::cout << "[7] generate keys 64-bit\n";
    RabinKeyPair kp;
    step("keygen64", [&]() {
        kp = generate_keys(64, 777);
        std::cout << "  n=" << kp.n.to_string() << "\n";
    });

    std::cout << "[8] encrypt/decrypt bytes\n";
    std::vector<unsigned char> data;
    for (int i = 0; i < 50; ++i) data.push_back((unsigned char)('A' + (i % 26)));
    step("enc", [&]() {
        auto cipher = encrypt_bytes(data, kp.n, 0xFF);
        std::cout << "  blocks=" << cipher.size() << "\n";
        step("dec", [&]() {
            auto dec = decrypt_bytes(cipher, kp.p, kp.q, 0xFF);
            if (dec.size() > data.size()) dec.resize(data.size());   // срез padding
            bool same = dec.size() == data.size();
            int first_bad = -1;
            for (size_t i = 0; i < dec.size(); ++i) {
                if (dec[i] != data[i]) { same = false; if (first_bad < 0) first_bad = (int)i; }
            }
            std::cout << "  dec size=" << dec.size() << " match=" << (same ? "YES" : "NO") << "\n";
            if (first_bad >= 0) {
                std::cout << "  первое расхождение: байт " << first_bad
                          << " ожидал " << (int)data[(size_t)first_bad]
                          << " получен " << (int)dec[(size_t)first_bad] << "\n";
                // блок и его корни
                size_t bi = (size_t)first_bad / 15;
                std::cout << "  блок " << bi << ", корни:\n";
                auto roots = decrypt_block_roots(cipher[bi], kp.p, kp.q);
                for (size_t k = 0; k < roots.size(); ++k) {
                    auto rb = roots[k].to_bytes_be();
                    std::cout << "    [" << k << "] len=" << rb.size() << " :";
                    for (size_t b = 0; b < rb.size() && b < 18; ++b) printf(" %02X", rb[b]);
                    std::cout << "\n";
                }
                int idx = choose_root_index(roots, 0xFF, 16);
                std::cout << "  выбран idx=" << idx << "\n";
            }
        });
    });

    std::cout << "[9] single block roots\n";
    {
        const BigInt& n = kp.n;
        size_t bb = (size_t)((n.bit_length() - 1) / 8);
        std::vector<unsigned char> mb;
        mb.push_back(0xFF);                                 // маркер
        for (size_t i = 0; i + 1 < bb; ++i) mb.push_back((unsigned char)('A' + i)); // payload
        BigInt m(mb);
        BigInt c = encrypt_block(m, n);
        std::cout << "  m bits=" << m.bit_length() << " n bits=" << n.bit_length()
                  << " m<n=" << (m < n ? "YES" : "NO") << " block_bytes=" << bb << "\n";
        auto roots = decrypt_block_roots(c, kp.p, kp.q);
        bool found = false; int real_idx = -1;
        for (size_t k = 0; k < roots.size(); ++k) {
            if (roots[k] == m) { found = true; real_idx = (int)k; }
        }
        int idx = choose_root_index(roots, 0xFF, bb);
        std::cout << "  m среди корней: " << (found ? "YES" : "NO") << " (idx=" << real_idx << ")\n";
        std::cout << "  choose_root_index=" << idx << "\n";
        // сравнить байты выбранного корня с ожидаемыми
        if (idx >= 0) {
            auto rb = roots[(size_t)idx].to_bytes_be();
            std::cout << "  выбранный корень байты (" << rb.size() << "):";
            for (size_t k = 0; k < rb.size() && k < 20; ++k)
                printf(" %02X", rb[k]);
            std::cout << "\n  ожидаемые m байты:";
            for (size_t k = 0; k < mb.size() && k < 20; ++k)
                printf(" %02X", mb[k]);
            std::cout << "\n";
        }
    }

    std::cout << "ALL DONE\n";
    return 0;
}

