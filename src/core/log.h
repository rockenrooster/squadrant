#pragma once
// Logging: stdout on the desktop, logcat on Android. Tags: SQUADRANT (everything), SQBENCH, SQSIM, SQLIFE, FLOW.

namespace sq {

enum class LogLevel { Info, Warn, Error };
void logf(LogLevel level, const char* tag, const char* fmt, ...) __attribute__((format(printf, 3, 4)));

// Warnings and errors logged so far (exit code 3 in debug builds counts GL messages separately).
int logWarningCount();

}  // namespace sq

#define SQ_LOG(...) ::sq::logf(::sq::LogLevel::Info, "SQUADRANT", __VA_ARGS__)
#define SQ_WARN(...) ::sq::logf(::sq::LogLevel::Warn, "SQUADRANT", __VA_ARGS__)
#define SQ_ERR(...) ::sq::logf(::sq::LogLevel::Error, "SQUADRANT", __VA_ARGS__)
#define SQ_TAG(tag, ...) ::sq::logf(::sq::LogLevel::Info, tag, __VA_ARGS__)
