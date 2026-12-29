
#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <cstdint>
#include <cctype>
#include <iomanip>
#include <sstream>
#include <array>
#include <random>
#include <algorithm>
#include <filesystem>

// Псевдоним для массива байтов.
using Bytes = std::vector<uint8_t>;

// ============================================================================
//  Вспомогательные функции для работы с шестнадцатеричными строками
// ============================================================================

// Значение шестнадцатеричного символа (0-15) или -1, если символ не hex.
static int hex_value(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

// Перевод hex-строки в массив байтов. Возвращает false при ошибке.
static bool hexToBytes(const std::string& hex, Bytes& out) {
    out.clear();
    if (hex.size() % 2 != 0) return false;
    out.reserve(hex.size() / 2);
    for (size_t i = 0; i < hex.size(); i += 2) {
        int h = hex_value(hex[i]);
        int l = hex_value(hex[i + 1]);
        if (h < 0 || l < 0) return false;
        out.push_back(uint8_t((h << 4) | l));
    }
    return true;
}


// Блок данных длиной 64 байта (512 бит).
struct Gost512 {
    uint8_t b[64];
};

// S-box (нелинейная подстановка «Пи»), 256 байт.
static const uint8_t GOST_PI[256] = {
        0xfc, 0xee, 0xdd, 0x11, 0xcf, 0x6e, 0x31, 0x16, 0xfb, 0xc4, 0xfa, 0xda, 0x23, 0xc5, 0x04, 0x4d,
        0xe9, 0x77, 0xf0, 0xdb, 0x93, 0x2e, 0x99, 0xba, 0x17, 0x36, 0xf1, 0xbb, 0x14, 0xcd, 0x5f, 0xc1,
        0xf9, 0x18, 0x65, 0x5a, 0xe2, 0x5c, 0xef, 0x21, 0x81, 0x1c, 0x3c, 0x42, 0x8b, 0x01, 0x8e, 0x4f,
        0x05, 0x84, 0x02, 0xae, 0xe3, 0x6a, 0x8f, 0xa0, 0x06, 0x0b, 0xed, 0x98, 0x7f, 0xd4, 0xd3, 0x1f,
        0xeb, 0x34, 0x2c, 0x51, 0xea, 0xc8, 0x48, 0xab, 0xf2, 0x2a, 0x68, 0xa2, 0xfd, 0x3a, 0xce, 0xcc,
        0xb5, 0x70, 0x0e, 0x56, 0x08, 0x0c, 0x76, 0x12, 0xbf, 0x72, 0x13, 0x47, 0x9c, 0xb7, 0x5d, 0x87,
        0x15, 0xa1, 0x96, 0x29, 0x10, 0x7b, 0x9a, 0xc7, 0xf3, 0x91, 0x78, 0x6f, 0x9d, 0x9e, 0xb2, 0xb1,
        0x32, 0x75, 0x19, 0x3d, 0xff, 0x35, 0x8a, 0x7e, 0x6d, 0x54, 0xc6, 0x80, 0xc3, 0xbd, 0x0d, 0x57,
        0xdf, 0xf5, 0x24, 0xa9, 0x3e, 0xa8, 0x43, 0xc9, 0xd7, 0x79, 0xd6, 0xf6, 0x7c, 0x22, 0xb9, 0x03,
        0xe0, 0x0f, 0xec, 0xde, 0x7a, 0x94, 0xb0, 0xbc, 0xdc, 0xe8, 0x28, 0x50, 0x4e, 0x33, 0x0a, 0x4a,
        0xa7, 0x97, 0x60, 0x73, 0x1e, 0x00, 0x62, 0x44, 0x1a, 0xb8, 0x38, 0x82, 0x64, 0x9f, 0x26, 0x41,
        0xad, 0x45, 0x46, 0x92, 0x27, 0x5e, 0x55, 0x2f, 0x8c, 0xa3, 0xa5, 0x7d, 0x69, 0xd5, 0x95, 0x3b,
        0x07, 0x58, 0xb3, 0x40, 0x86, 0xac, 0x1d, 0xf7, 0x30, 0x37, 0x6b, 0xe4, 0x88, 0xd9, 0xe7, 0x89,
        0xe1, 0x1b, 0x83, 0x49, 0x4c, 0x3f, 0xf8, 0xfe, 0x8d, 0x53, 0xaa, 0x90, 0xca, 0xd8, 0x85, 0x61,
        0x20, 0x71, 0x67, 0xa4, 0x2d, 0x2b, 0x09, 0x5b, 0xcb, 0x9b, 0x25, 0xd0, 0xbe, 0xe5, 0x6c, 0x52,
        0x59, 0xa6, 0x74, 0xd2, 0xe6, 0xf4, 0xb4, 0xc0, 0xd1, 0x66, 0xaf, 0xc2, 0x39, 0x4b, 0x63, 0xb6
};

// P-перестановка «Тау»: новый байт i берётся из старой позиции TAU[i].
static const int GOST_TAU[64] = {
        0, 8, 16, 24, 32, 40, 48, 56,
        1, 9, 17, 25, 33, 41, 49, 57,
        2, 10, 18, 26, 34, 42, 50, 58,
        3, 11, 19, 27, 35, 43, 51, 59,
        4, 12, 20, 28, 36, 44, 52, 60,
        5, 13, 21, 29, 37, 45, 53, 61,
        6, 14, 22, 30, 38, 46, 54, 62,
        7, 15, 23, 31, 39, 47, 55, 63
};

// Матрица A линейного преобразования L (64 строки по 64 бита).
static const uint64_t GOST_A[64] = {
        0x8e20faa72ba0b470ULL, 0x47107ddd9b505a38ULL, 0xad08b0e0c3282d1cULL, 0xd8045870ef14980eULL,
        0x6c022c38f90a4c07ULL, 0x3601161cf205268dULL, 0x1b8e0b0e798c13c8ULL, 0x83478b07b2468764ULL,
        0xa011d380818e8f40ULL, 0x5086e740ce47c920ULL, 0x2843fd2067adea10ULL, 0x14aff010bdd87508ULL,
        0x0ad97808d06cb404ULL, 0x05e23c0468365a02ULL, 0x8c711e02341b2d01ULL, 0x46b60f011a83988eULL,
        0x90dab52a387ae76fULL, 0x486dd4151c3dfdb9ULL, 0x24b86a840e90f0d2ULL, 0x125c354207487869ULL,
        0x092e94218d243cbaULL, 0x8a174a9ec8121e5dULL, 0x4585254f64090fa0ULL, 0xaccc9ca9328a8950ULL,
        0x9d4df05d5f661451ULL, 0xc0a878a0a1330aa6ULL, 0x60543c50de970553ULL, 0x302a1e286fc58ca7ULL,
        0x18150f14b9ec46ddULL, 0x0c84890ad27623e0ULL, 0x0642ca05693b9f70ULL, 0x0321658cba93c138ULL,
        0x86275df09ce8aaa8ULL, 0x439da0784e745554ULL, 0xafc0503c273aa42aULL, 0xd960281e9d1d5215ULL,
        0xe230140fc0802984ULL, 0x71180a8960409a42ULL, 0xb60c05ca30204d21ULL, 0x5b068c651810a89eULL,
        0x456c34887a3805b9ULL, 0xac361a443d1c8cd2ULL, 0x561b0d22900e4669ULL, 0x2b838811480723baULL,
        0x9bcf4486248d9f5dULL, 0xc3e9224312c8c1a0ULL, 0xeffa11af0964ee50ULL, 0xf97d86d98a327728ULL,
        0xe4fa2054a80b329cULL, 0x727d102a548b194eULL, 0x39b008152acb8227ULL, 0x9258048415eb419dULL,
        0x492c024284fbaec0ULL, 0xaa16012142f35760ULL, 0x550b8e9e21f7a530ULL, 0xa48b474f9ef5dc18ULL,
        0x70a6a56e2440598eULL, 0x3853dc371220a247ULL, 0x1ca76e95091051adULL, 0x0edd37c48a08a6d8ULL,
        0x07e095624504536cULL, 0x8d70c431ac02a736ULL, 0xc83862965601dd1bULL, 0x641c314b2b8ee083ULL
};

// 12 итерационных констант C (по 64 байта каждая), заданных одной hex-строкой.
static const char* GOST_C_HEX =
        "b1085bda1ecadae9ebcb2f81c0657c1f2f6a76432e45d016714eb88d7585c4fc4b7ce09192676901a2422a08a460d31505767436cc744d23dd806559f2a64507"
        "6fa3b58aa99d2f1a4fe39d460f70b5d7f3feea720a232b9861d55e0f16b501319ab5176b12d699585cb561c2db0aa7ca55dda21bd7cbcd56e679047021b19bb7"
        "f574dcac2bce2fc70a39fc286a3d843506f15e5f529c1f8bf2ea7514b1297b7bd3e20fe490359eb1c1c93a376062db09c2b6f443867adb31991e96f50aba0ab2"
        "ef1fdfb3e81566d2f948e1a05d71e4dd488e857e335c3c7d9d721cad685e353fa9d72c82ed03d675d8b71333935203be3453eaa193e837f1220cbebc84e3d12e"
        "4bea6bacad4747999a3f410c6ca923637f151c1f1686104a359e35d7800fffbdbfcd1747253af5a3dfff00b723271a167a56a27ea9ea63f5601758fd7c6cfe57"
        "ae4faeae1d3ad3d96fa4c33b7a3039c02d66c4f95142a46c187f9ab49af08ec6cffaa6b71c9ab7b40af21f66c2bec6b6bf71c57236904f35fa68407a46647d6e"
        "f4c70e16eeaac5ec51ac86febf240954399ec6c7e6bf87c9d3473e33197a93c90992abc52d822c3706476983284a05043517454ca23c4af38886564d3a14d493"
        "9b1f5b424d93c9a703e7aa020c6e41414eb7f8719c36de1e89b4443b4ddbc49af4892bcb929b069069d18d2bd1a5c42f36acc2355951a8d9a47f0dd4bf02e71e"
        "378f5a541631229b944c9ad8ec165fde3a7d3a1b258942243cd955b7e00d0984800a440bdbb2ceb17b2b8a9aa6079c540e38dc92cb1f2a607261445183235adb"
        "abbedea680056f52382ae548b2e4f3f38941e71cff8a78db1fffe18a1b3361039fe76702af69334b7a1e6c303b7652f43698fad1153bb6c374b4c7fb98459ced"
        "7bcd9ed0efc889fb3002c6cd635afe94d8fa6bbbebab076120018021148466798a1d71efea48b9caefbacd1d7d476e98dea2594ac06fd85d6bcaa4cd81f32d1b"
        "378ee767f11631bad21380b00449b17acda43c32bcdf1d77f82012d430219f9b5d80ef9d1891cc86e71da4aa88e12852faf417d5d9b21b9948bc924af11bd720";

// Побитовый XOR двух 512-битных блоков.
static Gost512 xor512(const Gost512& a, const Gost512& b) {
    Gost512 r;
    for (int i = 0; i < 64; ++i) r.b[i] = a.b[i] ^ b.b[i];
    return r;
}

// Сложение двух 512-битных блоков как больших чисел (little-endian, по байтам).
static Gost512 add512(const Gost512& a, const Gost512& b) {
    Gost512 r;
    unsigned carry = 0;
    for (int i = 0; i < 64; ++i) {
        unsigned s = unsigned(a.b[i]) + unsigned(b.b[i]) + carry;
        r.b[i] = uint8_t(s);
        carry = s >> 8;
    }
    return r;
}

// Формирование блока из 64-битного числа (little-endian).
static Gost512 from_u64(uint64_t v) {
    Gost512 r{};
    for (int i = 0; i < 8; ++i) r.b[i] = uint8_t(v >> (8 * i));
    return r;
}

// S: побайтовая нелинейная подстановка по таблице ГОСТ_PI.
static Gost512 S_transform(const Gost512& x) {
    Gost512 r;
    for (int i = 0; i < 64; ++i) r.b[i] = GOST_PI[x.b[i]];
    return r;
}

// P: перестановка байтов по таблице ГОСТ_TAU.
static Gost512 P_transform(const Gost512& x) {
    Gost512 r;
    for (int i = 0; i < 64; ++i) r.b[i] = x.b[GOST_TAU[i]];
    return r;
}

// L: линейное преобразование — умножение 64-битных слов на матрицу A.
static Gost512 L_transform(const Gost512& x) {
    Gost512 r;
    for (int k = 0; k < 8; ++k) {
        uint64_t val = 0;
        for (int j = 0; j < 8; ++j) val |= uint64_t(x.b[8 * k + j]) << (8 * j);
        uint64_t out = 0;
        for (int i = 0; i < 64; ++i)
            if ((val >> i) & 1ULL) out ^= GOST_A[63 - i];
        for (int j = 0; j < 8; ++j) r.b[8 * k + j] = uint8_t(out >> (8 * j));
    }
    return r;
}

// Композиция LPS(x) = L(P(S(x))).
static Gost512 LPS(const Gost512& x) {
    return L_transform(P_transform(S_transform(x)));
}

// Ленивая инициализация 12 итерационных констант C из hex-строки.
static const std::array<Gost512, 12>& gost_constants() {
    static const std::array<Gost512, 12> c = [] {
        std::array<Gost512, 12> res{};
        Bytes raw;
        hexToBytes(GOST_C_HEX, raw);
        for (int i = 0; i < 12; ++i)
            for (int j = 0; j < 64; ++j)
                res[i].b[j] = raw[i * 64 + 63 - j];
        return res;
    }();
    return c;
}

// Блочный шифр E(K, m): 12 раундов сети Фейстеля (для Стрибога).
static Gost512 E(const Gost512& K, const Gost512& m) {
    const std::array<Gost512, 12>& c = gost_constants();
    Gost512 state = m;
    Gost512 kcur = K;
    for (int i = 1; i <= 13; ++i) {
        state = xor512(state, kcur);
        if (i < 13) {
            state = LPS(state);
            kcur = LPS(xor512(kcur, c[i - 1]));
        }
    }
    return state;
}

// Функция сжатия g(N, m, h) = E(LPS(h XOR N), m) XOR h XOR m.
static Gost512 g(const Gost512& N, const Gost512& m, const Gost512& h) {
    Gost512 K = LPS(xor512(h, N));
    Gost512 t = E(K, m);
    t = xor512(t, h);
    t = xor512(t, m);
    return t;
}

// Чтение 64-байтного блока сообщения (с переворотом порядка байт — little-endian).
static Gost512 gost_block(const Bytes& msg, size_t off) {
    Gost512 m;
    for (int i = 0; i < 64; ++i) m.b[i] = msg[off + 63 - i];
    return m;
}

// Основной цикл хэширования Стрибога с заданным начальным вектором iv.
static Gost512 gost_hash_value(const Bytes& message, const Gost512& iv) {
    Gost512 h = iv;
    Gost512 N{};       // счётчик обработанных бит
    Gost512 epsilon{}; // контрольная сумма (сумма блоков)

    // Обработка полных 64-байтных блоков.
    size_t pos = message.size();
    while (pos >= 64) {
        pos -= 64;
        Gost512 m = gost_block(message, pos);
        h = g(N, m, h);
        N = add512(N, from_u64(512));
        epsilon = add512(epsilon, m);
    }

    // Дополнение сообщения: 0x01, затем нули (последний неполный блок).
    Gost512 m{};
    for (size_t i = 0; i < pos; ++i) m.b[pos - 1 - i] = message[i];
    m.b[pos] = 0x01;

    h = g(N, m, h);
    N = add512(N, from_u64(uint64_t(pos) * 8));
    epsilon = add512(epsilon, m);

    // Финальные два вызова с длиной и контрольной суммой.
    Gost512 zero{};
    h = g(zero, N, h);
    h = g(zero, epsilon, h);
    return h;
}

// 512-битный блок -> hex-строка (128 символов).
static std::string gost512_to_hex(const Gost512& v) {
    std::ostringstream ss;
    for (int i = 63; i >= 0; --i)
        ss << std::hex << std::setfill('0') << std::setw(2) << int(v.b[i]);
    return ss.str();
}

// Хэш сообщения по ГОСТ 34.11-2012 (нулевой начальный вектор для 512 бит).
static std::string gost_hash512(const Bytes& message) {
    Gost512 iv{};
    return gost512_to_hex(gost_hash_value(message, iv));
}

// ============================================================================
//  Модульная арифметика
// ============================================================================

static uint64_t mod_add(uint64_t a, uint64_t b, uint64_t m) {
    return (a + b) % m;
}

static uint64_t mod_mul(uint64_t a, uint64_t b, uint64_t m) {
    return (a * b) % m;
}

// Быстрое возведение в степень по модулю (алгоритм «square-and-multiply»).
static uint64_t mod_pow(uint64_t base, uint64_t exp, uint64_t mod) {
    uint64_t result = 1;
    base %= mod;
    while (exp > 0) {
        if (exp & 1) result = mod_mul(result, base, mod);
        base = mod_mul(base, base, mod);
        exp >>= 1;
    }
    return result;
}

// Первые 16 символов hex-хэша -> 64-битное число (для демо-подписи).
static uint64_t hash_to_u64(const std::string& hex_hash) {
    uint64_t v = 0;
    for (int i = 0; i < 16 && i < (int)hex_hash.size(); ++i) {
        v <<= 4;
        char c = hex_hash[i];
        if (c >= '0' && c <= '9') v |= (c - '0');
        else if (c >= 'a' && c <= 'f') v |= (c - 'a' + 10);
        else if (c >= 'A' && c <= 'F') v |= (c - 'A' + 10);
    }
    return v;
}

// ============================================================================
//  ЭЦП ГОСТ 34.10-2012 (демо-вариант на малых простых числах)
//
//  Реальная схема ГОСТ 34.10-2012 работает в группе точек эллиптической
//  кривой. Здесь для наглядности используется мультипликативная группа
//  Z_p* с подгруппой простого порядка q (по аналогии с алгоритмом DSA),
//  что позволяет продемонстрировать те же формулы на маленьких числах:
//
//  Ключи:  x — закрытый ключ (1..q-1),  y = g^x mod p — открытый ключ.
//  Подпись сообщения с хэшем h:
//      k — случайное число (1..q-1);
//      r = (g^k mod p) mod q;
//      s = (h + x*r) * k^(-1) mod q;
//  Проверка:
//      s != 0, r != 0;
//      v = ((g^(h*s^(-1)) * y^(r*s^(-1))) mod p) mod q;
//      подпись верна, если v == r.
// ============================================================================

static const uint64_t DEMO_P = 10091ULL; // большое простое число p
static const uint64_t DEMO_Q = 1009ULL;  // простое число q, q | (p-1)

// Поиск образующего g подгруппы порядка q: g = h^((p-1)/q) mod p, g != 1.
static uint64_t find_generator(uint64_t p, uint64_t q) {
    uint64_t exp = (p - 1) / q;
    for (uint64_t h = 2; h < p; ++h) {
        uint64_t g = mod_pow(h, exp, p);
        if (g != 1) return g;
    }
    return 0;
}

struct Signature {
    uint64_t r;
    uint64_t s;
};

// Формирование подписи (r, s) по значению хэша и закрытому ключу.
static Signature sign_demo(uint64_t hash_val, uint64_t private_key, uint64_t g) {
    Signature sig{};
    std::mt19937_64 rng(std::random_device{}());
    uint64_t k = 1 + (rng() % (DEMO_Q - 1));   // случайный одноразовый ключ k
    uint64_t gk = mod_pow(g, k, DEMO_P);
    sig.r = gk % DEMO_Q;
    uint64_t h = hash_val % DEMO_Q;
    uint64_t sum = mod_add(h, mod_mul(private_key, sig.r, DEMO_Q), DEMO_Q);
    uint64_t k_inv = mod_pow(k, DEMO_Q - 2, DEMO_Q); // k^(-1) по малой теореме Ферма
    sig.s = mod_mul(sum, k_inv, DEMO_Q);
    return sig;
}

// Проверка подписи по открытому ключу.
static bool verify_demo(uint64_t hash_val, uint64_t public_key,
                        const Signature& sig, uint64_t g) {
    if (sig.r == 0 || sig.r >= DEMO_Q) return false;
    if (sig.s == 0 || sig.s >= DEMO_Q) return false;
    uint64_t h = hash_val % DEMO_Q;
    uint64_t s_inv = mod_pow(sig.s, DEMO_Q - 2, DEMO_Q);
    uint64_t u1 = mod_mul(h, s_inv, DEMO_Q);
    uint64_t u2 = mod_mul(sig.r, s_inv, DEMO_Q);
    uint64_t v1 = mod_pow(g, u1, DEMO_P);
    uint64_t v2 = mod_pow(public_key, u2, DEMO_P);
    uint64_t v = mod_mul(v1, v2, DEMO_P) % DEMO_Q;
    return v == sig.r;
}

// ============================================================================
//  Работа с файлами и вводом/выводом
// ============================================================================

static std::string trim(const std::string& s) {
    size_t a = s.find_first_not_of(" \t\r\n");
    if (a == std::string::npos) return "";
    size_t b = s.find_last_not_of(" \t\r\n");
    return s.substr(a, b - a + 1);
}

static bool read_file_bytes(const std::string& name, Bytes& out) {
    std::ifstream f(name, std::ios::binary);
    if (!f) return false;
    f.seekg(0, std::ios::end);
    std::streamsize sz = f.tellg();
    f.seekg(0, std::ios::beg);
    out.resize(size_t(sz));
    if (sz > 0) f.read(reinterpret_cast<char*>(out.data()), sz);
    return true;
}

static bool write_file_text(const std::string& name, const std::string& text) {
    std::ofstream f(name, std::ios::binary);
    if (!f) return false;
    f.write(text.data(), std::streamsize(text.size()));
    return true;
}

static bool read_file_text(const std::string& name, std::string& out) {
    std::ifstream f(name);
    if (!f) return false;
    std::ostringstream ss;
    ss << f.rdbuf();
    out = ss.str();
    return true;
}

// ============================================================================
//  Список файлов в рабочей директории
// ============================================================================

namespace fs = std::filesystem;

// Расширения файлов, с которыми работает программа.
static const std::string SIGN_FILE_EXT = ".txt"; // файлы, которые можно подписать
static const std::string SIG_FILE_EXT  = ".sig"; // файлы подписей

// Имена файлов, которые не показывать в списке для подписи (регистронезависимо).
static const std::vector<std::string> EXCLUDED_SIGN_FILES = { "CMakeLists.txt" };

// Проверка, что строка s заканчивается на suffix (без учёта регистра).
static bool ends_with_ci(const std::string& s, const std::string& suffix) {
    if (s.size() < suffix.size()) return false;
    for (size_t i = 0; i < suffix.size(); ++i) {
        char a = char(std::tolower((unsigned char)s[s.size() - suffix.size() + i]));
        char b = char(std::tolower((unsigned char)suffix[i]));
        if (a != b) return false;
    }
    return true;
}

// Проверка строк на равенство без учёта регистра.
static bool equals_ci(const std::string& a, const std::string& b) {
    if (a.size() != b.size()) return false;
    for (size_t i = 0; i < a.size(); ++i)
        if (std::tolower((unsigned char)a[i]) != std::tolower((unsigned char)b[i]))
            return false;
    return true;
}

// Файлы, которые можно подписать: только с расширением .txt
// (за исключением имён из EXCLUDED_SIGN_FILES).
// Возвращает имена, отсортированные по алфавиту.
static std::vector<std::string> list_signable_files() {
    std::vector<std::string> files;
    for (const auto& entry : fs::directory_iterator(fs::current_path())) {
        if (!entry.is_regular_file()) continue;
        std::string name = entry.path().filename().string();
        if (!ends_with_ci(name, SIGN_FILE_EXT)) continue;

        bool excluded = false;
        for (const auto& ex : EXCLUDED_SIGN_FILES)
            if (equals_ci(name, ex)) { excluded = true; break; }
        if (excluded) continue;

        files.push_back(name);
    }
    std::sort(files.begin(), files.end());
    return files;
}

// Файлы подписей (*.sig) в рабочей директории.
static std::vector<std::string> list_sig_files() {
    std::vector<std::string> files;
    for (const auto& entry : fs::directory_iterator(fs::current_path())) {
        if (!entry.is_regular_file()) continue;
        std::string name = entry.path().filename().string();
        if (ends_with_ci(name, SIG_FILE_EXT))
            files.push_back(name);
    }
    std::sort(files.begin(), files.end());
    return files;
}

// Печатает нумерованный список и предлагает выбрать один элемент.
// Возвращает выбранное имя через параметр chosen.
static bool choose_from_list(const std::string& prompt,
                             const std::vector<std::string>& items,
                             std::string& chosen) {
    if (items.empty()) {
        std::cout << "No suitable files found in the directory.\n";
        return false;
    }
    std::cout << prompt << "\n";
    for (size_t i = 0; i < items.size(); ++i)
        std::cout << "  " << (i + 1) << " - " << items[i] << "\n";
    std::cout << "Select (1-" << items.size() << "): ";

    std::string line;
    if (!std::getline(std::cin, line)) return false;
    line = trim(line);
    if (line.empty()) return false;

    size_t idx = 0;
    try {
        idx = size_t(std::stoul(line));
    } catch (...) {
        return false;
    }
    if (idx < 1 || idx > items.size()) return false;

    chosen = items[idx - 1];
    return true;
}

// ============================================================================
//  Точка входа
// ============================================================================
int main() {
    std::cout << "=== GOST 34.10-2012 Digital Signature ===\n";

    // Генерация ключевой пары (демо).
    const uint64_t G = find_generator(DEMO_P, DEMO_Q);
    const uint64_t PRIVATE_KEY = 12345 % DEMO_Q;              // закрытый ключ x
    const uint64_t PUBLIC_KEY  = mod_pow(G, PRIVATE_KEY, DEMO_P); // открытый ключ y

    while (true) {
        std::cout << "\n=== Menu ===\n";
        std::cout << "1 - Sign file\n";
        std::cout << "2 - Verify signature\n";
        std::cout << "0 - Exit\n";
        std::cout << "Select option (0-2): ";

        std::string mode;
        if (!std::getline(std::cin, mode)) break;
        mode = trim(mode);

        if (mode == "0") break;

        if (mode == "1") {
            std::string in_name;
            if (!choose_from_list("TXT files available for signing:",
                                  list_signable_files(), in_name)) {
                continue;
            }

            std::string default_sig = in_name + ".sig";
            std::cout << "Signature file name (Enter for '" << default_sig << "'): ";
            std::string sig_name;
            if (!std::getline(std::cin, sig_name)) break;
            sig_name = trim(sig_name);
            if (sig_name.empty()) sig_name = default_sig;

            Bytes message;
            if (!read_file_bytes(in_name, message)) {
                std::cout << "Error reading file: " << in_name << "\n";
                continue;
            }

            std::string hash_hex = gost_hash512(message);
            uint64_t h = hash_to_u64(hash_hex);
            Signature sig = sign_demo(h, PRIVATE_KEY, G);

            std::ostringstream ss;
            ss << std::hex << std::setfill('0') << std::setw(16) << sig.r
               << std::setw(16) << sig.s;
            std::string sig_text = ss.str();

            if (!write_file_text(sig_name, sig_text + "\n")) {
                std::cout << "Error writing signature: " << sig_name << "\n";
                continue;
            }

            std::cout << "Message hash (GOST 34.11-2012): " << hash_hex << "\n";
            std::cout << "Signature saved to " << sig_name << "\n";
            continue;
        }

        if (mode == "2") {
            std::string sig_name;
            if (!choose_from_list("Signature files available:",
                                  list_sig_files(), sig_name)) {
                continue;
            }

            // Автоподбор файла сообщения: имя подписи без суффикса ".sig".
            std::string in_name;
            std::string base = sig_name.substr(0, sig_name.size() - 4);
            if (fs::exists(base) && fs::is_regular_file(base)) {
                in_name = base;
                std::cout << "Using message file: " << in_name << "\n";
            } else {
                if (!choose_from_list("Select TXT file to verify:",
                                      list_signable_files(), in_name)) {
                    continue;
                }
            }

            Bytes message;
            if (!read_file_bytes(in_name, message)) {
                std::cout << "Error reading file: " << in_name << "\n";
                continue;
            }

            std::string sig_text;
            if (!read_file_text(sig_name, sig_text)) {
                std::cout << "Error reading signature: " << sig_name << "\n";
                continue;
            }
            sig_text = trim(sig_text);
            if (sig_text.size() < 32) {
                std::cout << "Invalid signature file format.\n";
                continue;
            }

            std::string r_hex = sig_text.substr(0, 16);
            std::string s_hex = sig_text.substr(16, 16);
            Signature sig{};
            sig.r = std::stoull(r_hex, nullptr, 16);
            sig.s = std::stoull(s_hex, nullptr, 16);

            std::string hash_hex = gost_hash512(message);
            uint64_t h = hash_to_u64(hash_hex);

            std::cout << "Message hash (GOST 34.11-2012): " << hash_hex << "\n";
            std::cout << "Signature from file: r = " << r_hex << ", s = " << s_hex << "\n";

            bool ok = verify_demo(h, PUBLIC_KEY, sig, G);

            std::cout << "Verification result: " << (ok ? "VALID" : "INVALID") << "\n";
            continue;
        }

        std::cout << "Invalid selection.\n";
    }

    return 0;
}
