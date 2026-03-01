import 'package:dio/dio.dart';

import '../storage/secure_storage.dart';
import 'api_exception.dart';
import 'auth_interceptor.dart';

/// Configured Dio HTTP client for FinParse API.
///
/// Base URL, timeouts, and auth interceptor are set up here.
/// All API calls should go through this client.
class ApiClient {
  /// Create the API client with auth interceptor.
  ApiClient({
    required SecureStorage secureStorage,
    String? baseUrl,
  }) : _dio = Dio(
    BaseOptions(
      // DECISION: Default to localhost:8000 for dev.
      // Override via environment config in production.
      baseUrl: baseUrl ?? 'http://10.0.2.2:8000/api/v1',
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 30),
      sendTimeout: const Duration(seconds: 15),
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    ),
  ) {
    _dio.interceptors.add(
      AuthInterceptor(
        dio: _dio,
        secureStorage: secureStorage,
      ),
    );
  }

  final Dio _dio;

  /// Access the underlying Dio instance for direct use if needed.
  Dio get dio => _dio;

  /// Perform a GET request.
  Future<Response<T>> get<T>(
    String path, {
    Map<String, dynamic>? queryParameters,
  }) async {
    try {
      return await _dio.get<T>(path, queryParameters: queryParameters);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  /// Perform a POST request.
  Future<Response<T>> post<T>(
    String path, {
    Object? data,
  }) async {
    try {
      return await _dio.post<T>(path, data: data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  /// Perform a PATCH request.
  Future<Response<T>> patch<T>(
    String path, {
    Object? data,
  }) async {
    try {
      return await _dio.patch<T>(path, data: data);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  /// Perform a DELETE request.
  Future<Response<T>> delete<T>(String path) async {
    try {
      return await _dio.delete<T>(path);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  /// Convert DioException to typed ApiException.
  ApiException _handleError(DioException e) {
    if (e.response?.data is Map<String, dynamic>) {
      final data = e.response!.data as Map<String, dynamic>;
      final error = data['error'] as Map<String, dynamic>?;
      if (error != null) {
        final code = error['code'] as String? ?? 'UNKNOWN';
        return ApiException(
          code: code,
          message: ApiException.userMessage(code),
          statusCode: e.response?.statusCode ?? 0,
        );
      }
    }

    if (e.type == DioExceptionType.connectionTimeout ||
        e.type == DioExceptionType.receiveTimeout) {
      return const ApiException(
        code: 'NETWORK_ERROR',
        message: 'Connection timed out. Please check your internet.',
        statusCode: 0,
      );
    }

    if (e.type == DioExceptionType.connectionError) {
      return const ApiException(
        code: 'NETWORK_ERROR',
        message: 'No internet. Changes saved locally.',
        statusCode: 0,
      );
    }

    return ApiException(
      code: 'SERVER_ERROR',
      message: "Something went wrong. We're looking into it.",
      statusCode: e.response?.statusCode ?? 0,
    );
  }
}
