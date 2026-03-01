import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Online/offline state provider.
///
/// Listens to connectivity changes and exposes a simple bool.
class ConnectivityNotifier extends StateNotifier<bool> {
  /// Create the notifier and start listening.
  ConnectivityNotifier() : super(true) {
    _subscription = Connectivity().onConnectivityChanged.listen(_update);
    _checkInitial();
  }

  StreamSubscription<List<ConnectivityResult>>? _subscription;

  Future<void> _checkInitial() async {
    final results = await Connectivity().checkConnectivity();
    _update(results);
  }

  void _update(List<ConnectivityResult> results) {
    state = results.any((r) => r != ConnectivityResult.none);
  }

  @override
  void dispose() {
    _subscription?.cancel();
    super.dispose();
  }
}

/// Provider exposing current connectivity state (true = online).
final connectivityProvider =
    StateNotifierProvider<ConnectivityNotifier, bool>((ref) {
  return ConnectivityNotifier();
});
