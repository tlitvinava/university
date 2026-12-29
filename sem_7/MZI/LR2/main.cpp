#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

#include "modes_stb.h"
#include "stb34101.h"

using namespace stb;

namespace fs = std::filesystem;

#ifdef _WIN32
// Печать UTF-8 строки. На реальной консоли используем WriteConsoleW (надёжный рендеринг
// кириллицы в любом терминале). При перенаправлении вывода (пайп/файл) пишем байты UTF-8.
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

// HEX-строка -> фиксированное число байт (дополнение слева нулями / усечение).
static std::vector<uint8_t> parseHexFixed(const std::string& hex, size_t nbytes) {
    std::string clean;
    for (char c : hex) {
        if (isxdigit((unsigned char)c)) clean.push_back(c);
    }
    while (clean.size() < nbytes * 2) clean.insert(clean.begin(), '0');
    if (clean.size() > nbytes * 2) clean = clean.substr(clean.size() - nbytes * 2);
    return hexToBytes(clean);
}

// Сравнение расширения файла без учёта регистра.
static bool iext(const std::string& name, const std::string& ext) {
    if (name.size() <= ext.size()) return false;
    size_t p = name.size() - ext.size();
    for (size_t i = 0; i < ext.size(); i++) {
        if (tolower((unsigned char)name[p + i]) != tolower((unsigned char)ext[i])) return false;
    }
    return true;
}

// Если имя файла имеет вид <prefix><число><suffix>, вернуть это число, иначе 0.
static int numInName(const std::string& name, const std::string& prefix, const std::string& suffix) {
    if (name.size() <= prefix.size() + suffix.size()) return 0;
    if (name.compare(0, prefix.size(), prefix) != 0) return 0;
    if (name.compare(name.size() - suffix.size(), suffix.size(), suffix) != 0) return 0;
    std::string mid = name.substr(prefix.size(), name.size() - prefix.size() - suffix.size());
    if (mid.empty()) return 0;
    for (char c : mid) {
        if (!isdigit((unsigned char)c)) return 0;
    }
    try { return std::stoi(mid); } catch (...) { return 0; }
}

// Выбор текстового файла в текущей папке по номеру.
static std::string selectInputFile() {
    std::vector<fs::path> inputs;
    for (const auto& e : fs::directory_iterator(fs::current_path())) {
        if (!e.is_regular_file()) continue;
        std::string name = e.path().filename().string();
        // предлагаем .txt, кроме наших же расшифрованных файлов dec*.txt
        if (iext(name, ".txt") && name.compare(0, 3, "dec") != 0)
            inputs.push_back(e.path());
    }
    if (inputs.empty()) {
        printErr("В текущей папке не найдено текстовых файлов (.txt)\n");
        exit(1);
    }

    print("\nДоступные текстовые файлы (выберите номер):\n");
    for (size_t i = 0; i < inputs.size(); i++)
        print("  " + std::to_string(i + 1) + ") " + inputs[i].filename().string() + "\n");
    print("Ваш выбор: ");

    int sel;
    std::cin >> sel;
    std::cin.ignore();
    if (sel < 1 || (size_t)sel > inputs.size()) {
        printErr("Некорректный номер\n");
        exit(1);
    }
    return inputs[sel - 1].string();
}

// Автоматические имена выходных файлов: encN.bin / decN.txt (N выбирается свободным).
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

int main() {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
#endif
    setlocale(LC_ALL, "Russian");
    print("=== Лабораторная работа №2. СТБ 34.101.31-2011 ===\n\n");

    print("Введите ключ в HEX (32 байта = 64 символа; пустая строка = ключ по умолчанию):\n");
    std::string keyHex;
    std::getline(std::cin, keyHex);

    STB34101 cipher;
    if (keyHex.empty())
        cipher.setDefaults();
    else
        cipher.setKeyFromHex(keyHex);

    print("\nРежимы:\n"
          "  1 - простая замена (блок 128 бит)\n"
          "  2 - гаммирование с обратной связью (CFB)\n");
    print("Выберите режим: ");
    int mode;
    std::cin >> mode;
    std::cin.ignore();

    std::string inPath = selectInputFile();
    print("Выбран файл: " + std::string(fs::path(inPath).filename().string()) + "\n");

    std::string encPath, decPath;
    nextOutputNames(encPath, decPath);
    print("Зашифрованный файл: " + encPath + "\n");
    print("Расшифрованный файл: " + decPath + "\n");

    std::string syncHex;
    if (mode == 2) {
        print("Синхропосылка в HEX (16 байт = 32 символа; пустая = по умолчанию):\n");
        std::getline(std::cin, syncHex);
        if (syncHex.empty()) syncHex = "0102030405060708090A0B0C0D0E0F10";
    }
    std::vector<uint8_t> sync = parseHexFixed(syncHex, 16);

    std::vector<uint8_t> plain = readFile(inPath, "исходный");
    std::vector<uint8_t> enc, dec;
    switch (mode) {
        case 1:
            enc = modes::simpleSubstitutionEncrypt(cipher, plain);
            dec = modes::simpleSubstitutionDecrypt(cipher, enc);
            dec.resize(plain.size());   // убрать нулевой паддинг простой замены
            break;
        case 2:
            enc = modes::cfbEncrypt(cipher, plain, sync);
            dec = modes::cfbDecrypt(cipher, enc, sync);
            break;
        default:
            printErr("Неверный режим\n");
            return 1;
    }

    writeFile(encPath, enc, "зашифрованный");
    writeFile(decPath, dec, "расшифрованный");

    bool ok = (dec.size() == plain.size());
    if (ok) {
        for (size_t i = 0; i < plain.size(); i++) {
            if (plain[i] != dec[i]) { ok = false; break; }
        }
    }

    print("\nГотово.\n");
    print("Размер исходного: " + std::to_string(plain.size()) + " байт\n");
    print("Размер шифр-файла: " + std::to_string(enc.size()) + " байт\n");
    print("Размер расшифрованного: " + std::to_string(dec.size()) + " байт\n");
    print(ok ? "Проверка: расшифрованный файл полностью совпал с исходным.\n"
             : "ВНИМАНИЕ: расшифрованный файл НЕ совпал с исходным.\n");
    return ok ? 0 : 1;
}