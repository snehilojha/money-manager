import '../../core/storage/secure_storage.dart';
import '../remote/auth_api.dart';

/// Repository combining remote auth API with local token storage.
///
/// Single source of truth for authentication state.
class AuthRepository {
  /// Create with API and storage dependencies.
  AuthRepository({
    required AuthApi authApi,
    required SecureStorage secureStorage,
  })  : _api = authApi,
        _storage = secureStorage;

  final AuthApi _api;
  final SecureStorage _storage;

  /// Register a new user and store tokens.
  Future<Map<String, dynamic>> register({
    required String email,
    required String password,
    String? phone,
  }) async {
    final result = await _api.register(
      email: email,
      password: password,
      phone: phone,
    );
    await _saveTokensFromResponse(result);
    return result;
  }

  /// Login and store tokens.
  Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) async {
    final result = await _api.login(email: email, password: password);
    await _saveTokensFromResponse(result);
    return result;
  }

  /// Logout and clear stored tokens.
  Future<void> logout() async {
    final refreshToken = await _storage.getRefreshToken();
    if (refreshToken != null && refreshToken.isNotEmpty) {
      try {
        await _api.logout(refreshToken: refreshToken);
      } catch (_) {
        // Best effort — clear local tokens regardless
      }
    }
    await _storage.clearTokens();
  }

  /// Check if the user has stored tokens (may still be expired).
  Future<bool> isLoggedIn() async {
    return _storage.hasTokens();
  }

  /// Get current user profile.
  Future<Map<String, dynamic>> getMe() async {
    return _api.getMe();
  }

  /// Extract and save tokens from an auth response.
  Future<void> _saveTokensFromResponse(Map<String, dynamic> response) async {
    final data = response['data'] as Map<String, dynamic>?;
    if (data == null) return;

    final accessToken = data['access_token'] as String?;
    final refreshToken = data['refresh_token'] as String?;

    if (accessToken != null && refreshToken != null) {
      await _storage.saveTokens(
        accessToken: accessToken,
        refreshToken: refreshToken,
      );
    }
  }
}
