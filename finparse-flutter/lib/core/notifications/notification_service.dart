import 'package:flutter_local_notifications/flutter_local_notifications.dart';

/// Notification service for local and server-sent alerts.
///
/// Notification types per spec:
/// - BUDGET_WARNING: spend crosses alert_at_percent
/// - BUDGET_EXCEEDED: spend crosses 100%
/// - SYNC_FAILED: sync queue stuck for >24 hours
/// - ANOMALY_DETECTED: server-sent (FCM)
/// - WEEKLY_SUMMARY: server-sent (FCM)
class NotificationService {
  /// Singleton instance.
  static final NotificationService _instance = NotificationService._();

  /// Access the singleton.
  factory NotificationService() => _instance;

  NotificationService._();

  final FlutterLocalNotificationsPlugin _plugin =
      FlutterLocalNotificationsPlugin();

  bool _initialized = false;

  /// Initialize the notification plugin with platform-specific settings.
  Future<void> init() async {
    if (_initialized) return;

    const androidSettings = AndroidInitializationSettings('@mipmap/ic_launcher');
    const iosSettings = DarwinInitializationSettings(
      requestAlertPermission: true,
      requestBadgePermission: true,
      requestSoundPermission: true,
    );

    const settings = InitializationSettings(
      android: androidSettings,
      iOS: iosSettings,
    );

    await _plugin.initialize(
      settings,
      onDidReceiveNotificationResponse: _onNotificationTap,
    );

    _initialized = true;
  }

  /// Show a budget warning notification (local).
  Future<void> showBudgetWarning({
    required String categoryName,
    required int percentUsed,
  }) async {
    await _show(
      id: _NotificationIds.budgetWarning,
      title: 'Budget Alert',
      body: '$categoryName is at $percentUsed% of your budget',
      channelId: 'budget_alerts',
      channelName: 'Budget Alerts',
    );
  }

  /// Show a budget exceeded notification (local).
  Future<void> showBudgetExceeded({
    required String categoryName,
    required String amountOver,
  }) async {
    await _show(
      id: _NotificationIds.budgetExceeded,
      title: 'Budget Exceeded',
      body: '$categoryName budget exceeded by $amountOver',
      channelId: 'budget_alerts',
      channelName: 'Budget Alerts',
    );
  }

  /// Show a sync failure notification (local).
  Future<void> showSyncFailed({required int pendingCount}) async {
    await _show(
      id: _NotificationIds.syncFailed,
      title: 'Sync Issue',
      body: '$pendingCount changes couldn\'t be synced. Tap to retry.',
      channelId: 'sync_status',
      channelName: 'Sync Status',
    );
  }

  /// Display a notification with the given parameters.
  Future<void> _show({
    required int id,
    required String title,
    required String body,
    required String channelId,
    required String channelName,
  }) async {
    final androidDetails = AndroidNotificationDetails(
      channelId,
      channelName,
      importance: Importance.high,
      priority: Priority.high,
    );

    const iosDetails = DarwinNotificationDetails(
      presentAlert: true,
      presentBadge: true,
      presentSound: true,
    );

    final details = NotificationDetails(
      android: androidDetails,
      iOS: iosDetails,
    );

    await _plugin.show(id, title, body, details);
  }

  /// Handle notification tap — navigate to relevant screen.
  void _onNotificationTap(NotificationResponse response) {
    // TODO: Use go_router to navigate based on notification payload
    // The payload should contain a route path or action identifier
  }
}

/// Stable notification IDs for dedup and update.
abstract final class _NotificationIds {
  static const int budgetWarning = 1001;
  static const int budgetExceeded = 1002;
  static const int syncFailed = 2001;
  // TODO: Use when FCM is integrated
  // static const int anomalyDetected = 3001;
  // static const int weeklySummary = 4001;
}
