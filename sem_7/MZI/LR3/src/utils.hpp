#ifndef UTILS_HPP
#define UTILS_HPP

#include "bigint.hpp"

bool is_prime_mr(const BigInt& n, int rounds = 5);
BigInt generate_prime_mod3(int bits, unsigned int seed = 123456789u);
BigInt gcd(const BigInt& a, const BigInt& b);
bool extended_gcd(const BigInt& a, const BigInt& b, BigInt& x, BigInt& y);
BigInt mod_inv(const BigInt& a, const BigInt& m); // a*x≡1 mod m, если gcd==1
BigInt random_bigint_bits(int bits, unsigned int seed);

#endif // UTILS_HPP
