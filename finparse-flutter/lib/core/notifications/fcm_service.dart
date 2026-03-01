/// Firebase Cloud Messaging service placeholder.
///
/// FCM handles server-sent notifications:
/// - ANOMALY_DETECTED: transaction 3x+ usual for merchant
/// - WEEKLY_SUMMARY: Sunday digest of weekly spending
///
/// Setup steps (to be completed when Firebase is configured):
/// 1. Add google-services.json (Android) and GoogleService-Info.plist (iOS)
/// 2. Initialize Firebase in main.dart
/// 3. Request notification permission
/// 4. Get FCM token and send to backend on auth
/// 5. Refresh FCM token periodically
///
/// DECISION: FCM setup is deferred to when Firebase project is created.
/// The notification_service.dart handles all local notifications now.
/// This file documents the integration plan.
class FcmService {
  /// Initialize FCM — call after Firebase.initializeApp().
  Future<void> init() async {
    // TODO: Implement when Firebase is configured
    // final messaging = FirebaseMessaging.instance;
    // await messaging.requestPermission();
    // final token = await messaging.getToken();
    // Send token to backend via API
  }

  /// Get the current FCM token for backend registration.
  Future<String?> getToken() async {
    // TODO: return FirebaseMessaging.instance.getToken();
    return null;
  }

  /// Handle incoming FCM messages when app is in foreground.
  void setupForegroundHandler() {
    // TODO: FirebaseMessaging.onMessage.listen((message) {
    //   NotificationService().show(...);
    // });
  }

  /// Handle notification tap from background/terminated state.
  void setupBackgroundHandler() {
    // TODO: FirebaseMessaging.onMessageOpenedApp.listen((message) {
    //   Navigate to relevant screen based on message data
    // });
  }
}
