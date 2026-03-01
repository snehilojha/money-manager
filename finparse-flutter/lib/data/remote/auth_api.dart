import '../../core/network/api_client.dart';

/// Remote API calls for authentication endpoints.
class AuthApi {
  /// Create with an API client instance.
  AuthApi({required ApiClient apiClient}) : _client = apiClient;

  final ApiClient _client;

  /// Register a new user account.
  Future<Map<String, dynamic>> register({
    required String email,
    required String password,
    String? phone,
  }) async {
    final response = await _client.post<Map<String, dynamic>>(
      '/auth/register',
      data: {
        'email': email,
        'password': password,
        if (phone case final p?) 'phone': p,
      },
    );
    return response.data!;
  }

  /// Login with email and password.
  Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) async {
    final response = await _client.post<Map<String, dynamic>>(
      '/auth/login',
      data: {'email': email, 'password': password},
    );
    return response.data!;
  }

  /// Refresh tokens using a valid refresh token.
  Future<Map<String, dynamic>> refresh({
    required String refreshToken,
  }) async {
    final response = await _client.post<Map<String, dynamic>>(
      '/auth/refresh',
      data: {'refresh_token': refreshToken},
    );
    return response.data!;
  }

  /// Logout — revoke the refresh token.
  Future<void> logout({required String refreshToken}) async {
    await _client.post<Map<String, dynamic>>(
      '/auth/logout',
      data: {'refresh_token': refreshToken},
    );
  }

  /// Get current user profile.
  Future<Map<String, dynamic>> getMe() async {
    final response = await _client.get<Map<String, dynamic>>('/auth/me');
    return response.data!;
  }
}
