import 'dart:async';

import '../../core/network/api_client.dart';

/// Sync queue processor for offline-first mutations.
///
/// Rules per spec:
/// - Write local → enqueue → show in UI immediately (optimistic)
/// - SyncService runs on: app foreground, connectivity restored, every 5 min
/// - Process queue oldest-first, max 3 retries per item, exponential backoff
/// - Conflict resolution: server wins on conflicts
/// - Failed items after 3 retries: mark as needs_manual_review
class SyncService {
  /// Create with API client dependency.
  SyncService({required ApiClient apiClient}) : _client = apiClient;

  // TODO: Use _client for queue processing after Drift codegen
  // ignore: unused_field
  final ApiClient _client;
  Timer? _periodicTimer;
  bool _isSyncing = false;

  /// Maximum retry attempts before marking as failed.
  static const int maxRetries = 3;

  /// Start the periodic sync timer (every 5 minutes).
  void startPeriodicSync() {
    _periodicTimer?.cancel();
    _periodicTimer = Timer.periodic(
      const Duration(minutes: 5),
      (_) => processQueue(),
    );
  }

  /// Stop the periodic sync timer.
  void stopPeriodicSync() {
    _periodicTimer?.cancel();
    _periodicTimer = null;
  }

  /// Process all pending items in the sync queue.
  ///
  /// Processes oldest-first. Each item is retried up to [maxRetries] times
  /// with exponential backoff.
  Future<void> processQueue() async {
    if (_isSyncing) return;
    _isSyncing = true;

    try {
      // TODO: Implement actual queue processing when Drift codegen is run.
      // 1. Query all pending sync items ordered by createdAt ASC
      // 2. For each item:
      //    a. Attempt to sync via API
      //    b. On success: delete from queue
      //    c. On failure: increment attempts, set lastError
      //    d. If attempts >= maxRetries: mark as needs_manual_review
    } finally {
      _isSyncing = false;
    }
  }

  /// Enqueue a mutation for sync.
  ///
  /// Called after every local write operation.
  Future<void> enqueue({
    required String entityType,
    required String entityId,
    required String operation,
    required Map<String, dynamic> payload,
  }) async {
    // TODO: Insert into Drift SyncQueue table when codegen is run.
    // For now this is a no-op placeholder.
  }

  /// Dispose resources.
  void dispose() {
    stopPeriodicSync();
  }
}
