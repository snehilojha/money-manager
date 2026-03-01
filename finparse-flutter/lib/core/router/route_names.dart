/// Route name constants for go_router navigation.
///
/// All route paths and names are defined here to avoid magic strings.
abstract final class RouteNames {
  // --- Auth ---
  static const String splash = 'splash';
  static const String splashPath = '/';

  static const String login = 'login';
  static const String loginPath = '/login';

  static const String register = 'register';
  static const String registerPath = '/register';

  // --- Main Shell (bottom nav) ---
  static const String dashboard = 'dashboard';
  static const String dashboardPath = '/dashboard';

  static const String transactions = 'transactions';
  static const String transactionsPath = '/transactions';

  static const String budgets = 'budgets';
  static const String budgetsPath = '/budgets';

  static const String insights = 'insights';
  static const String insightsPath = '/insights';

  // --- Detail screens ---
  static const String transactionDetail = 'transaction-detail';
  static const String transactionDetailPath = ':id';

  static const String budgetDetail = 'budget-detail';
  static const String budgetDetailPath = ':id';

  // --- Modal flows ---
  static const String reviewQueue = 'review-queue';
  static const String reviewQueuePath = '/review';

  static const String smsPermission = 'sms-permission';
  static const String smsPermissionPath = '/sms-permission';

  static const String manualSms = 'manual-sms';
  static const String manualSmsPath = '/manual-sms';
}
