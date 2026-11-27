#pragma once
// The tests' one macro (TECH_SPEC 10.2: plain checks, no framework).

#include <cstdio>

namespace sq::test {
extern int g_failures, g_checks;
extern const char* g_test;
}  // namespace sq::test

#define SQ_CHECK(cond)                                                                                   \
    do {                                                                                                 \
        ++::sq::test::g_checks;                                                                          \
        if (!(cond)) {                                                                                   \
            ++::sq::test::g_failures;                                                                    \
            std::printf("  FAIL [%s] %s:%d: %s\n", ::sq::test::g_test, __FILE__, __LINE__, #cond);      \
        }                                                                                                \
    } while (0)
