#include <fstream>
#include <iostream>
#include <string>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

#include "cipher_modes.h"
#include "gost28147.h"

using namespace gost;

#ifdef _WIN32
static void print(const std::string& s) {
    HANDLE h = GetStdHandle(STD_OUTPUT_HANDLE);
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), NULL, 0);
    std::wstring w(n, 0);
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &w[0], n);
    DWORD written;
    if (!WriteConsoleW(h, w.c_str(), n, &written, NULL))
        std::cout << s;
}
static void printErr(const std::string& s) {
    HANDLE h = GetStdHandle(STD_ERROR_HANDLE);
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), NULL, 0);
    std::wstring w(n, 0);
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &w[0], n);
    DWORD written;
    if (!WriteConsoleW(h, w.c_str(), n, &written, NULL))
        std::cerr << s;
}
#else
static void print(const std::string& s) { std::cout << s; }
static void printErr(const std::string& s) { std::cerr << s; }
#endif

static std::vector<uint8_t> readFile(const std::string& path, const std::string& what) {
    std::ifstream f(path, std::ios::binary);
    if (!f) { printErr("Ошибка: не удалось открыть файл " + what + ": " + path + "\n"); exit(1); }
    std::vector<uint8_t> data((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    return data;
}

static void writeFile(const std::string& path, const std::vector<uint8_t>& data, const std::string& what) {
    std::ofstream f(path, std::ios::binary);
    if (!f) { printErr("Ошибка: не удалось записать файл " + what + ": " + path + "\n"); exit(1); }
    f.write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
}

static std::vector<uint8_t> parseIV(const std::string& s) {
    if (s.size() >= 8) {
        std::vector<uint8_t> iv(s.begin(), s.begin() + 8);
        return iv;
    }
    std::vector<uint8_t> iv(8, 0);
    for (size_t i = 0; i < s.size(); i++) iv[i] = (uint8_t)s[i];
    return iv;
}

int main() {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
#endif
    setlocale(LC_ALL, "Russian");
    print("=== Лабораторная работа №1. ГОСТ 28147-89 ===\n\n");

    print("Введите ключ в HEX (32 байта = 64 символа, или меньше - дополнится нулями):\n");
    std::string keyHex;
    std::getline(std::cin, keyHex);

    GOST28147 cipher;
    if (keyHex.empty())
        cipher.setDefaults();
    else
        cipher.setKeyFromHex(keyHex);

    print("\nРежимы:\n"
          "  1 - простая замена\n"
          "  2 - гаммирование\n"
          "  3 - гаммирование с обратной связью\n"
          "  4 - генерация имитоприставки\n");
    print("Выберите режим: ");
    int mode;
    std::cin >> mode;
    std::cin.ignore();

    std::string inPath, encPath, decPath;
    print("Путь к исходному файлу (.txt): ");
    std::getline(std::cin, inPath);
    print("Путь для зашифрованного файла: ");
    std::getline(std::cin, encPath);
    print("Путь для расшифрованного файла: ");
    std::getline(std::cin, decPath);

    std::string syncText;
    if (mode == 2 || mode == 3) {
        print("Синхропосылка (текст до 8 символов): ");
        std::getline(std::cin, syncText);
        if (syncText.empty()) syncText = "12345678";
    }

    std::vector<uint8_t> plain = readFile(inPath, "исходный");
    std::vector<uint8_t> iv = parseIV(syncText);

    std::vector<uint8_t> enc, dec;
    switch (mode) {
        case 1:
            enc = modes::simpleSubstitutionEncrypt(cipher, plain);
            dec = modes::simpleSubstitutionDecrypt(cipher, enc);
            break;
        case 2:
            enc = modes::gammirovanie(cipher, plain, iv);
            dec = modes::gammirovanie(cipher, enc, iv);
            break;
        case 3:
            enc = modes::gammirovanieFeedbackEncrypt(cipher, plain, iv);
            dec = modes::gammirovanieFeedbackDecrypt(cipher, enc, iv);
            break;
        case 4: {
            std::vector<uint8_t> im = modes::imitovstavka(cipher, plain);
            print("\nИмитоприставка: " + bytesToHex(im) + "\n");
            writeFile(encPath, plain, "копия-исходного");
            dec = plain;
            return 0;
        }
        default:
            printErr("Неверный режим\n");
            return 1;
    }

    writeFile(encPath, enc, "зашифрованный");
    writeFile(decPath, dec, "расшифрованный");

    print("\nГотово.\n");
    print("Размер исходного: " + std::to_string(plain.size()) + " байт\n");
    print("Размер шифр-файла: " + std::to_string(enc.size()) + " байт\n");
    print("Размер расшифрованного: " + std::to_string(dec.size()) + " байт\n");

    size_t cmp = plain.size() < dec.size() ? plain.size() : dec.size();
    bool ok = (cmp == plain.size());
    if (ok) {
        for (size_t i = 0; i < cmp; i++)
            if (plain[i] != dec[i]) { ok = false; break; }
    }
    print(ok ? "Проверка: расшифрованный текст полностью совпал с исходным.\n"
             : "ВНИМАНИЕ: расшифрованный текст НЕ совпал с исходным.\n");
    return 0;
}