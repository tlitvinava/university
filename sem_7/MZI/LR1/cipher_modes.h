#ifndef CIPHER_MODES_H
#define CIPHER_MODES_H

#include <cstdint>
#include <string>
#include <vector>

#include "gost28147.h"

namespace modes {

std::vector<uint8_t> simpleSubstitutionEncrypt(const gost::GOST28147& c, const std::vector<uint8_t>& data);
std::vector<uint8_t> simpleSubstitutionDecrypt(const gost::GOST28147& c, const std::vector<uint8_t>& data);

std::vector<uint8_t> gammirovanie(const gost::GOST28147& c, const std::vector<uint8_t>& data,
                                  const std::vector<uint8_t>& initVector);

std::vector<uint8_t> gammirovanieFeedbackEncrypt(const gost::GOST28147& c, const std::vector<uint8_t>& data,
                                                 const std::vector<uint8_t>& initVector);
std::vector<uint8_t> gammirovanieFeedbackDecrypt(const gost::GOST28147& c, const std::vector<uint8_t>& data,
                                                 const std::vector<uint8_t>& initVector);

std::vector<uint8_t> imitovstavka(const gost::GOST28147& c, const std::vector<uint8_t>& data);

} // namespace modes

#endif