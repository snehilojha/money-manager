import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/storage/secure_storage.dart';
import '../../../data/remote/auth_api.dart';
import '../../../data/repositories/auth_repository.dart';

/// Authentication state.
enum AuthStatus {
  /// Initial state — checking stored tokens.
  unknown,

  /// User is authenticated with valid tokens.
  authenticated,

  /// User is not authenticated.
  unauthenticated,

  /// Auth operation in progress.
  loading,
}

/// Authentication state notifier.
///
/// Manages login, register, logout, and token checking.
class AuthState {
  /// Create an auth state.
  const AuthState({
    this.status = AuthStatus.unknown,
    this.error,
    this.userEmail,
  });

  /// Current auth status.
  final AuthStatus status;

  /// Error message if auth operation failed.
  final String? error;

  /// Logged-in user's email.
  final String? userEmail;

  /// Create a copy with updated fields.
  AuthState copyWith({
    AuthStatus? status,
    String? error,
    String? userEmail,
  }) {
    return AuthState(
      status: status ?? this.status,
      error: error,
      userEmail: userEmail ?? this.userEmail,
    );
  }
}

/// Auth state notifier managing authentication lifecycle.
class AuthNotifier extends StateNotifier<AuthState> {
  /// Create the notifier with dependencies.
  AuthNotifier({
    required AuthRepository repository,
  })  : _repo = repository,
        super(const AuthState());

  final AuthRepository _repo;

  /// Check if user has stored tokens on app launch.
  Future<void> checkAuthStatus() async {
    final loggedIn = await _repo.isLoggedIn();
    state = state.copyWith(
      status: loggedIn ? AuthStatus.authenticated : AuthStatus.unauthenticated,
    );
  }

  /// Register a new user.
  Future<void> register({
    required String email,
    required String password,
    String? phone,
  }) async {
    state = state.copyWith(status: AuthStatus.loading, error: null);
    try {
      await _repo.register(email: email, password: password, phone: phone);
      state = state.copyWith(
        status: AuthStatus.authenticated,
        userEmail: email,
      );
    } catch (e) {
      state = state.copyWith(
        status: AuthStatus.unauthenticated,
        error: e.toString(),
      );
    }
  }

  /// Login with email and password.
  Future<void> login({
    required String email,
    required String password,
  }) async {
    state = state.copyWith(status: AuthStatus.loading, error: null);
    try {
      await _repo.login(email: email, password: password);
      state = state.copyWith(
        status: AuthStatus.authenticated,
        userEmail: email,
      );
    } catch (e) {
      state = state.copyWith(
        status: AuthStatus.unauthenticated,
        error: e.toString(),
      );
    }
  }

  /// Logout and clear tokens.
  Future<void> logout() async {
    await _repo.logout();
    state = const AuthState(status: AuthStatus.unauthenticated);
  }

  /// Clear any error message.
  void clearError() {
    state = state.copyWith(error: null);
  }
}

// --- Providers ---

/// Secure storage provider.
final secureStorageProvider = Provider<SecureStorage>((ref) {
  return SecureStorage();
});

/// API client provider.
final apiClientProvider = Provider<ApiClient>((ref) {
  final storage = ref.watch(secureStorageProvider);
  return ApiClient(secureStorage: storage);
});

/// Auth API provider.
final authApiProvider = Provider<AuthApi>((ref) {
  final client = ref.watch(apiClientProvider);
  return AuthApi(apiClient: client);
});

/// Auth repository provider.
final authRepositoryProvider = Provider<AuthRepository>((ref) {
  final api = ref.watch(authApiProvider);
  final storage = ref.watch(secureStorageProvider);
  return AuthRepository(authApi: api, secureStorage: storage);
});

/// Auth state provider — the main auth notifier.
final authProvider = StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  final repo = ref.watch(authRepositoryProvider);
  return AuthNotifier(repository: repo);
});
