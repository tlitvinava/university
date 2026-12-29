#ifndef MODES_STB_H
#define MODES_STB_H

#include <cstdint>
#include <vector>

#include "stb34101.h"

namespace modes {

// Режим простой замены (блок 128 бит). Данные дополняются нулями до кратности 16 байт;
// размер зашифрованного файла будет кратен 16 байт.
std::vector<uint8_t> simpleSubstitutionEncrypt(const stb::STB34101& c, const std::vector<uint8_t>& data);
std::vector<uint8_t> simpleSubstitutionDecrypt(const stb::STB34101& c, const std::vector<uint8_t>& data);

// Режим гаммирования с обратной связью (CFB). Синхропосылка — 16 байт (128 бит).
// Длина выходных данных равна длине входных (последний блок может быть короче 16 байт).
std::vector<uint8_t> cfbEncrypt(const stb::STB34101& c, const std::vector<uint8_t>& data,
                                const std::vector<uint8_t>& sync);
std::vector<uint8_t> cfbDecrypt(const stb::STB34101& c, const std::vector<uint8_t>& data,
                                const std::vector<uint8_t>& sync);

} // namespace modes

#endif