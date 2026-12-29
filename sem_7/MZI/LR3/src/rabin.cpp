#include "rabin.hpp"
#include "utils.hpp"

#include <chrono>
#include <vector>

RabinKeyPair generate_keys(int bits, unsigned int seed) {
    RabinKeyPair kp;
    if (seed == 0) {
        seed = (unsigned int)std::chrono::high_resolution_clock::now().time_since_epoch().count();
    }
    kp.p = generate_prime_mod3(bits, seed);
    kp.q = generate_prime_mod3(bits, seed + 123);
    while (kp.q == kp.p) {
        kp.q = generate_prime_mod3(bits, seed + 456);
    }
    kp.n = kp.p * kp.q;
    return kp;
}

BigInt encrypt_block(const BigInt& m, const BigInt& n) {
    // c = (m*m) mod n
    BigInt c = BigInt::mulmod(m, m, n);
    return c;
}

std::vector<BigInt> decrypt_block_roots(const BigInt& c, const BigInt& p, const BigInt& q) {
    std::vector<BigInt> roots;
    // m_p = c^((p+1)/4) mod p, m_q = c^((q+1)/4) mod q
    BigInt p1 = p + BigInt(1);
    BigInt q1 = q + BigInt(1);
    BigInt p_exp; BigInt pr;
    BigInt::divmod(p1, BigInt(4), p_exp, pr);
    BigInt q_exp; BigInt qr;
    BigInt::divmod(q1, BigInt(4), q_exp, qr);
    BigInt m_p = BigInt::mod_pow(c, p_exp, p);
    BigInt m_q = BigInt::mod_pow(c, q_exp, q);
    // найти y_p, y_q через extended_gcd(p,q,...)
    BigInt y_p, y_q;
    // extended_gcd(p,q,y_p,y_q): хотим y_p*p + y_q*q = 1
    extended_gcd(p, q, y_p, y_q);
    BigInt n_key = p * q;
    // r = (y_p*p*m_q + y_q*q*m_p) mod n
    BigInt val1 = BigInt::mod(BigInt::mod(BigInt::mod(y_p, n_key) * p, n_key) * m_q, n_key);
    BigInt val2 = BigInt::mod(BigInt::mod(BigInt::mod(y_q, n_key) * q, n_key) * m_p, n_key);
    // все 4 корня нормализуются в диапазон [0, n)
    BigInt r  = BigInt::mod(val1 + val2, n_key);
    BigInt rm = BigInt::mod(-r, n_key);
    BigInt s  = BigInt::mod(val1 - val2, n_key);
    BigInt sm = BigInt::mod(-s, n_key);
    roots.push_back(r);
    roots.push_back(rm);
    roots.push_back(s);
    roots.push_back(sm);
    return roots;
}

int choose_root_index(const std::vector<BigInt>& roots, unsigned char marker, size_t block_bytes) {
    for (size_t idx = 0; idx < roots.size(); ++idx) {
        auto bytes = roots[idx].to_bytes_be();
        // дополнить слева нулями до фиксированной длины блока
        if (bytes.size() > block_bytes) continue;      // блок не помещается в n
        if (bytes.size() < block_bytes)
            bytes.insert(bytes.begin(), block_bytes - bytes.size(), 0);
        if (bytes[0] == marker) return (int)idx;
    }
    return -1;
}
