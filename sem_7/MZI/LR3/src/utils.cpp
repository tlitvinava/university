#include "bigint.hpp"
#include "utils.hpp"

#include <chrono>
#include <random>
#include <vector>

static std::mt19937_64& get_rng(unsigned int seed) {
    static bool init = false;
    static std::mt19937_64 rng;
    if (!init || seed != 0) {
        if (seed == 0) {
            rng.seed((unsigned long long)std::chrono::high_resolution_clock::now().time_since_epoch().count());
        } else {
            rng.seed((unsigned long long)seed * 131542391ULL);
        }
        init = true;
    }
    return rng;
}

BigInt random_bigint_bits(int bits, unsigned int seed) {
    if (bits <= 0) return BigInt(0);
    std::mt19937_64& rng = get_rng(seed);
    int bytes = (bits + 7) / 8;
    std::vector<unsigned char> b((size_t)bytes, 0);
    for (int i = 0; i < bytes; ++i) b[(size_t)i] = (unsigned char)(rng() & 0xFFULL);
    int msb_bit = bits - 1;
    int msb_byte = msb_bit / 8;
    int msb_off  = msb_bit % 8;
    b[(size_t)msb_byte] |= (unsigned char)(1 << msb_off);
    b[(size_t)(bytes - 1)] |= 0x01;
    int extra = bytes * 8 - bits;
    if (extra > 0) b[0] &= (unsigned char)(0xFF >> extra);
    return BigInt(b);
}

BigInt gcd(const BigInt& a, const BigInt& b) {
    BigInt x = a % b;
    if (x.is_zero()) return b;
    return gcd(b, x);
}

bool extended_gcd(const BigInt& a, const BigInt& b, BigInt& x, BigInt& y) {
    if (b.is_zero()) { x = BigInt(1); y = BigInt(0); return true; }
    BigInt x1, y1, q, r;
    BigInt::divmod(a, b, q, r);
    if (!extended_gcd(b, r, x1, y1)) return false;
    x = y1;
    y = x1 - q * y1;
    return true;
}

BigInt mod_inv(const BigInt& a, const BigInt& m) {
    BigInt x, y;
    if (!extended_gcd(a, m, x, y)) return BigInt(0);
    BigInt r = BigInt::mod(x, m);
    return r;
}

static bool miller_rabin_test(const BigInt& n, const BigInt& a) {
    if (a >= n) return true;
    BigInt d = n - BigInt(1);
    int r_exp = 0;
    while (d.is_even() && !d.is_zero()) {
        r_exp++;
        BigInt qd, rd;
        BigInt::divmod(d, BigInt(2), qd, rd);
        d = qd;
    }
    BigInt x = BigInt::mod_pow(a, d, n);
    if (x == BigInt(1) || x == n - BigInt(1)) return true;
    for (int i = 0; i < r_exp - 1; ++i) {
        x = BigInt::mod_pow(x, BigInt(2), n);
        if (x == n - BigInt(1)) return true;
    }
    return false;
}

bool is_prime_mr(const BigInt& n, int rounds) {
    if (n <= BigInt(1)) return false;
    if (n <= BigInt(3)) return true;
    if (n.is_even() || (n % BigInt(3)) == BigInt(0)) return false;
    // быстрый отсев малыми простыми
    const unsigned long smalls[] = {5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97,101};
    for (unsigned long s : smalls) {
        BigInt dd((unsigned long long)s);
        BigInt sqr = dd * dd;
        if (sqr > n) break;
        BigInt r = n % dd;
        if (r.is_zero()) return false;
    }
    std::vector<BigInt> bases;
    if (rounds <= 0) rounds = 4;
    if (rounds > 7) rounds = 7;
    bases.push_back(BigInt(2));
    if (rounds > 1) bases.push_back(BigInt(325));
    if (rounds > 2) bases.push_back(BigInt(9375));
    if (rounds > 3) bases.push_back(BigInt(28178));
    if (rounds > 4) bases.push_back(BigInt(450775));
    if (rounds > 5) bases.push_back(BigInt(9780504));
    if (rounds > 6) bases.push_back(BigInt(179526502));
    for (const auto& a : bases) {
        if (!miller_rabin_test(n, a)) return false;
    }
    return true;
}

BigInt generate_prime_mod3(int bits, unsigned int seed) {
    for (int attempt = 0; attempt < 5000; ++attempt) {
        BigInt p = random_bigint_bits(bits, seed + (unsigned int)attempt * 131542391u);
        BigInt r4 = p % BigInt(4);
        if (r4 == BigInt(0)) p = p + BigInt(3);
        else if (r4 == BigInt(1)) p = p + BigInt(2);
        else if (r4 == BigInt(2)) p = p + BigInt(1);
        if (p.is_even()) p = p + BigInt(1);
        if (is_prime_mr(p, 5)) return p;
        p = p + BigInt(4);
        if (is_prime_mr(p, 5)) return p;
    }
    return BigInt(7);
}
