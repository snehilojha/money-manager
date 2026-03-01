import 'package:dio/dio.dart';

import '../storage/secure_storage.dart';

/// JWT auth interceptor for Dio.
///
/// Behavior per spec:
/// 1. Attach Bearer token to every request
/// 2. On 401: pause queue, attempt silent refresh
/// 3. On refresh success: retry original request with new token
/// 4. On refresh failure: clear tokens, redirect to login
/// 5. Never surface token refresh to user — it must be invisible
class AuthInterceptor extends Interceptor {
  /// Create the interceptor with Dio instance and secure storage.
  AuthInterceptor({
    required Dio dio,
    required SecureStorage secureStorage,
  })  : _dio = dio,
        _storage = secureStorage;

  final Dio _dio;
  final SecureStorage _storage;
  bool _isRefreshing = false;

  /// Callback to trigger navigation to login screen.
  /// Set this from the app layer.
  static void Function()? onAuthFailure;

  @override
  void onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    // Attach Bearer token to every request
    final token = await _storage.getAccessToken();
    if (token != null && token.isNotEmpty) {
      options.headers['Authorization'] = 'Bearer $token';
    }
    handler.next(options);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) async {
    if (err.response?.statusCode != 401) {
      return handler.next(err);
    }

    // Avoid infinite refresh loops
    if (_isRefreshing) {
      return handler.next(err);
    }

    // Skip refresh for auth endpoints themselves
    final path = err.requestOptions.path;
    if (path.contains('/auth/login') ||
        path.contains('/auth/register') ||
        path.contains('/auth/refresh')) {
      return handler.next(err);
    }

    _isRefreshing = true;

    try {
      final refreshToken = await _storage.getRefreshToken();
      if (refreshToken == null || refreshToken.isEmpty) {
        await _handleAuthFailure();
        return handler.next(err);
      }

      // Attempt silent refresh using a separate Dio instance
      // to avoid interceptor recursion
      final refreshDio = Dio(BaseOptions(
        baseUrl: _dio.options.baseUrl,
        headers: {'Content-Type': 'application/json'},
      ));

      final response = await refreshDio.post<Map<String, dynamic>>(
        '/auth/refresh',
        data: {'refresh_token': refreshToken},
      );

      final data = response.data?['data'] as Map<String, dynamic>?;
      if (data == null) {
        await _handleAuthFailure();
        return handler.next(err);
      }

      final newAccessToken = data['access_token'] as String;
      final newRefreshToken = data['refresh_token'] as String;

      // Store new tokens
      await _storage.saveTokens(
        accessToken: newAccessToken,
        refreshToken: newRefreshToken,
      );

      // Retry original request with new token
      final retryOptions = err.requestOptions;
      retryOptions.headers['Authorization'] = 'Bearer $newAccessToken';

      final retryResponse = await _dio.fetch(retryOptions);
      return handler.resolve(retryResponse);
    } catch (_) {
      await _handleAuthFailure();
      return handler.next(err);
    } finally {
      _isRefreshing = false;
    }
  }

  /// Clear tokens and trigger navigation to login.
  Future<void> _handleAuthFailure() async {
    await _storage.clearTokens();
    onAuthFailure?.call();
  }
}
