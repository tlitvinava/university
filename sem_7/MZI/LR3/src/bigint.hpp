#ifndef BIGINT_HPP
#define BIGINT_HPP

#include <boost/multiprecision/cpp_int.hpp>

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

// Обёртка над boost::multiprecision::cpp_int — вся арифметика делегируется
// Boost (деление, mod, mod_pow корректны и эффективны).
class BigInt {
public:
    BigInt();
    explicit BigInt(unsigned long long val);
    explicit BigInt(const std::string& s);
    explicit BigInt(const std::vector<unsigned char>& bytes_be);
    explicit BigInt(const boost::multiprecision::cpp_int& v);

    const boost::multiprecision::cpp_int& raw() const { return x; }

    std::string to_string() const;
    std::vector<unsigned char> to_bytes_be() const;
    int bit_length() const;
    bool is_zero() const;
    bool is_odd() const;
    bool is_even() const;

    bool operator==(const BigInt& o) const;
    bool operator!=(const BigInt& o) const;
    bool operator<(const BigInt& o) const;
    bool operator<=(const BigInt& o) const;
    bool operator>(const BigInt& o) const;
    bool operator>=(const BigInt& o) const;

    BigInt operator+(const BigInt& o) const;
    BigInt operator-(const BigInt& o) const;
    BigInt operator-() const;   // унарный минус
    BigInt operator*(const BigInt& o) const;
    BigInt operator/(const BigInt& o) const;
    BigInt operator%(const BigInt& o) const;
    BigInt& operator+=(const BigInt& o);
    BigInt& operator-=(const BigInt& o);
    BigInt& operator*=(const BigInt& o);

    static void divmod(const BigInt& a, const BigInt& b, BigInt& q, BigInt& r);
    static BigInt mod(const BigInt& a, const BigInt& m);
    static BigInt addmod(const BigInt& a, const BigInt& b, const BigInt& m);
    static BigInt submod(const BigInt& a, const BigInt& b, const BigInt& m);
    static BigInt mulmod(const BigInt& a, const BigInt& b, const BigInt& m);
    static BigInt mod_pow(const BigInt& base, const BigInt& exp, const BigInt& mod);

private:
    boost::multiprecision::cpp_int x;
};

#endif // BIGINT_HPP
