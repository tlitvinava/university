#include "bigint.hpp"

#include <algorithm>
#include <string>
#include <vector>

using boost::multiprecision::cpp_int;

BigInt::BigInt() : x(0) {}
BigInt::BigInt(unsigned long long val) : x(val) {}
BigInt::BigInt(const cpp_int& v) : x(v) {}

BigInt::BigInt(const std::string& s) {
    // cpp_int принимает десятичную строку со знаком
    std::string clean;
    for (char c : s) {
        if ((c >= '0' && c <= '9') || c == '-' || c == '+') clean.push_back(c);
    }
    if (clean.empty() || clean == "-" || clean == "+") clean = "0";
    x = cpp_int(clean);
}

BigInt::BigInt(const std::vector<unsigned char>& bytes_be) {
    x = 0;
    for (unsigned char b : bytes_be) {
        x <<= 8;
        x |= (unsigned int)b;
    }
}

std::string BigInt::to_string() const { return x.str(); }

std::vector<unsigned char> BigInt::to_bytes_be() const {
    cpp_int t = (x < 0) ? -x : x;
    std::vector<unsigned char> out;
    while (t > 0) {
        out.push_back((unsigned char)(t & 0xFF));
        t >>= 8;
    }
    if (out.empty()) out.push_back(0);
    std::reverse(out.begin(), out.end());
    return out;
}

int BigInt::bit_length() const {
    if (x == 0) return 0;
    cpp_int t = (x < 0) ? -x : x;
    return (int)boost::multiprecision::msb(t) + 1;
}

bool BigInt::is_zero() const { return x == 0; }
bool BigInt::is_odd() const { return (x & 1) != 0; }
bool BigInt::is_even() const { return (x & 1) == 0; }

bool BigInt::operator==(const BigInt& o) const { return x == o.x; }
bool BigInt::operator!=(const BigInt& o) const { return x != o.x; }
bool BigInt::operator<(const BigInt& o) const { return x < o.x; }
bool BigInt::operator<=(const BigInt& o) const { return x <= o.x; }
bool BigInt::operator>(const BigInt& o) const { return x > o.x; }
bool BigInt::operator>=(const BigInt& o) const { return x >= o.x; }

BigInt BigInt::operator+(const BigInt& o) const { return BigInt(x + o.x); }
BigInt BigInt::operator-(const BigInt& o) const { return BigInt(x - o.x); }
BigInt BigInt::operator-() const { return BigInt(-x); }
BigInt BigInt::operator*(const BigInt& o) const { return BigInt(x * o.x); }
BigInt BigInt::operator/(const BigInt& o) const { return BigInt(x / o.x); }
BigInt BigInt::operator%(const BigInt& o) const { return BigInt(x % o.x); }
BigInt& BigInt::operator+=(const BigInt& o) { x += o.x; return *this; }
BigInt& BigInt::operator-=(const BigInt& o) { x -= o.x; return *this; }
BigInt& BigInt::operator*=(const BigInt& o) { x *= o.x; return *this; }

void BigInt::divmod(const BigInt& a, const BigInt& b, BigInt& q, BigInt& r) {
    if (b.x == 0) { q = BigInt(); r = BigInt(); return; }
    q = BigInt(a.x / b.x);
    r = BigInt(a.x % b.x);
}

BigInt BigInt::mod(const BigInt& a, const BigInt& m) {
    if (m.x == 0) return BigInt();
    cpp_int r = a.x % m.x;
    if (r < 0) r += m.x;
    return BigInt(r);
}

BigInt BigInt::addmod(const BigInt& a, const BigInt& b, const BigInt& m) {
    return mod(BigInt(a.x + b.x), m);
}

BigInt BigInt::submod(const BigInt& a, const BigInt& b, const BigInt& m) {
    return mod(BigInt(a.x - b.x), m);
}

BigInt BigInt::mulmod(const BigInt& a, const BigInt& b, const BigInt& m) {
    return mod(BigInt(a.x * b.x), m);
}

BigInt BigInt::mod_pow(const BigInt& base, const BigInt& exp, const BigInt& mod) {
    if (mod.x == 0) return BigInt();
    if (exp.x < 0) return BigInt();
    cpp_int e = exp.x;
    cpp_int b = base.x % mod.x;
    if (b < 0) b += mod.x;
    // powm: быстрое возведение в степень по модулю
    cpp_int r = boost::multiprecision::powm(b, e, mod.x);
    if (r < 0) r += mod.x;
    return BigInt(r);
}
