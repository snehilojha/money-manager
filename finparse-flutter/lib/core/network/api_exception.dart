/// Typed API exceptions mapped from backend error codes.
///
/// Every error has a user-facing message that is helpful, not technical.
class ApiException implements Exception {
  /// Create an API exception from backend error response.
  const ApiException({
    required this.code,
    required this.message,
    required this.statusCode,
  });

  /// Backend error code (e.g. "INVALID_CREDENTIALS").
  final String code;

  /// User-facing error message.
  final String message;

  /// HTTP status code.
  final int statusCode;

  /// Map common error codes to user-friendly messages.
  static String userMessage(String code) {
    return switch (code) {
      'INVALID_CREDENTIALS' => 'Invalid email or password',
      'TOKEN_EXPIRED' => 'Session expired. Please log in again.',
      'INVALID_TOKEN' => 'Session expired. Please log in again.',
      'PARSE_FAILED' => "Couldn't read this SMS. Try editing manually.",
      'RATE_LIMITED' => 'Too many requests. Please wait a moment.',
      'EMAIL_EXISTS' => 'This email is already registered.',
      'NOT_FOUND' => 'Item not found.',
      'SERVER_ERROR' => "Something went wrong. We're looking into it.",
      'NETWORK_ERROR' => 'No internet. Changes saved locally.',
      _ => 'An unexpected error occurred.',
    };
  }

  @override
  String toString() => 'ApiException($code: $message, status=$statusCode)';
}
