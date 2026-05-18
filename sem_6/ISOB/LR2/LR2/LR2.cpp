#include <iostream>
#include <fstream>
#include <string>
#include <locale>
#include <codecvt>

using namespace std;

wstring readFile(const string& path) {
    wifstream file(path);
    file.imbue(locale(file.getloc(), new codecvt_utf8<wchar_t>));
    return wstring((istreambuf_iterator<wchar_t>(file)), istreambuf_iterator<wchar_t>());
}

void writeFile(const string& path, const wstring& text) {
    wofstream file(path);
    file.imbue(locale(file.getloc(), new codecvt_utf8<wchar_t>));
    file << text;
}

wstring caesarEncrypt(const wstring& text, int shift) {
    wstring result;
    for (wchar_t c : text) result += wchar_t((c + shift) % 65536);
    return result;
}

wstring caesarDecrypt(const wstring& text, int shift) {
    wstring result;
    for (wchar_t c : text) result += wchar_t((c - shift + 65536) % 65536);
    return result;
}

wstring vigenereEncrypt(const wstring& text, const wstring& key) {
    wstring result;
    int keyIndex = 0;
    for (wchar_t c : text) {
        wchar_t k = key[keyIndex % key.size()];
        result += wchar_t((c + k) % 65536);
        keyIndex++;
    }
    return result;
}

wstring vigenereDecrypt(const wstring& text, const wstring& key) {
    wstring result;
    int keyIndex = 0;
    for (wchar_t c : text) {
        wchar_t k = key[keyIndex % key.size()];
        result += wchar_t((c - k + 65536) % 65536);
        keyIndex++;
    }
    return result;
}

int main() {
    system("chcp 65001 > nul");
    locale::global(locale(""));

    string inputPath = "C:/Users/tlitv/source/university_labs/sem_6/ISOB/LR2/original.txt";
    string caesarEnc = "C:/Users/tlitv/source/university_labs/sem_6/ISOB/LR2/caesar_encrypted.txt";
    string caesarDec = "C:/Users/tlitv/source/university_labs/sem_6/ISOB/LR2/caesar_decrypted.txt";
    string vigEnc = "C:/Users/tlitv/source/university_labs/sem_6/ISOB/LR2/vigenere_encrypted.txt";
    string vigDec = "C:/Users/tlitv/source/university_labs/sem_6/ISOB/LR2/vigenere_decrypted.txt";

    int shift;
    string shiftInput;

    while (true) {
        cout << "Enter Caesar shift (0..1000000): ";
        cin >> shiftInput;

        bool isNumber = true;
        for (char c : shiftInput) {
            if (!isdigit(c)) {
                isNumber = false;
                break;
            }
        }

        if (!isNumber) {
            cout << "Invalid input. Only digits are allowed.\n";
            continue;
        }

        try {
            shift = stoi(shiftInput);
        }
        catch (...) {
            cout << "Invalid number format. Try again.\n";
            continue;
        }

        if (shift < 0 || shift > 1000000) {
            cout << "Number must be between 0 and 1000000.\n";
            continue;
        }

        break;
    }

    cin.ignore();
    wstring vigKey;
    wcout << L"Enter Vigenere key (any characters allowed): ";
    getline(wcin, vigKey);

    if (vigKey.empty()) {
        cout << "Key cannot be empty.\n";
        return 0;
    }

    wstring original = readFile(inputPath);

    wstring caesarEncrypted = caesarEncrypt(original, shift);
    writeFile(caesarEnc, caesarEncrypted);

    wstring caesarDecrypted = caesarDecrypt(caesarEncrypted, shift);
    writeFile(caesarDec, caesarDecrypted);

    wcout << L"\nCaesar: " << (original == caesarDecrypted ? L"success" : L"failure") << L"\n";

    wstring vigEncrypted = vigenereEncrypt(original, vigKey);
    writeFile(vigEnc, vigEncrypted);

    wstring vigDecrypted = vigenereDecrypt(vigEncrypted, vigKey);
    writeFile(vigDec, vigDecrypted);

    wcout << L"Vigenere: " << (original == vigDecrypted ? L"success" : L"failure") << L"\n";

    return 0;
}


