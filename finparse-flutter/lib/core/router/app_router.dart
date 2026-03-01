import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../features/auth/screens/login_screen.dart';
import '../../features/auth/screens/register_screen.dart';
import '../../features/budgets/screens/budgets_screen.dart';
import '../../features/dashboard/screens/dashboard_screen.dart';
import '../../features/insights/screens/insights_screen.dart';
import '../../features/review_queue/screens/review_queue_screen.dart';
import '../../features/sms/screens/manual_sms_screen.dart';
import '../../features/sms/screens/sms_permission_screen.dart';
import '../../features/transactions/screens/transaction_detail_screen.dart';
import '../../features/transactions/screens/transaction_list_screen.dart';
import 'route_names.dart';

/// Placeholder for screens not yet built.
class _PlaceholderScreen extends StatelessWidget {
  const _PlaceholderScreen({required this.title});
  final String title;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(child: Text(title, style: const TextStyle(fontSize: 24))),
    );
  }
}

/// Global navigator key for go_router.
final rootNavigatorKey = GlobalKey<NavigatorState>();

/// Shell navigator key for bottom nav shell.
final shellNavigatorKey = GlobalKey<NavigatorState>();

/// Build the app router with all routes defined.
///
/// Auth guard redirects unauthenticated users to login.
/// Bottom nav shell wraps the 4 main tabs.
GoRouter buildAppRouter({required bool isAuthenticated}) {
  return GoRouter(
    navigatorKey: rootNavigatorKey,
    initialLocation: RouteNames.splashPath,
    debugLogDiagnostics: true,
    redirect: (BuildContext context, GoRouterState state) {
      final isOnAuth = state.matchedLocation == RouteNames.loginPath ||
          state.matchedLocation == RouteNames.registerPath;
      final isOnSplash = state.matchedLocation == RouteNames.splashPath;

      if (!isAuthenticated && !isOnAuth && !isOnSplash) {
        return RouteNames.loginPath;
      }
      if (isAuthenticated && isOnAuth) {
        return RouteNames.dashboardPath;
      }
      if (isAuthenticated && isOnSplash) {
        return RouteNames.dashboardPath;
      }
      return null;
    },
    routes: [
      // Splash
      GoRoute(
        path: RouteNames.splashPath,
        name: RouteNames.splash,
        builder: (context, state) =>
            const _PlaceholderScreen(title: 'Splash'),
      ),

      // Auth
      GoRoute(
        path: RouteNames.loginPath,
        name: RouteNames.login,
        builder: (context, state) => const LoginScreen(),
      ),
      GoRoute(
        path: RouteNames.registerPath,
        name: RouteNames.register,
        builder: (context, state) => const RegisterScreen(),
      ),

      // Main Shell with bottom navigation
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) {
          return _MainShell(navigationShell: navigationShell);
        },
        branches: [
          // Tab 1: Dashboard
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: RouteNames.dashboardPath,
                name: RouteNames.dashboard,
                builder: (context, state) => const DashboardScreen(),
              ),
            ],
          ),

          // Tab 2: Transactions
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: RouteNames.transactionsPath,
                name: RouteNames.transactions,
                builder: (context, state) =>
                    const TransactionListScreen(),
                routes: [
                  GoRoute(
                    path: RouteNames.transactionDetailPath,
                    name: RouteNames.transactionDetail,
                    builder: (context, state) {
                      final id = state.pathParameters['id'] ?? '';
                      return TransactionDetailScreen(transactionId: id);
                    },
                  ),
                ],
              ),
            ],
          ),

          // Tab 3: Budgets
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: RouteNames.budgetsPath,
                name: RouteNames.budgets,
                builder: (context, state) => const BudgetsScreen(),
                routes: [
                  GoRoute(
                    path: RouteNames.budgetDetailPath,
                    name: RouteNames.budgetDetail,
                    builder: (context, state) {
                      final id = state.pathParameters['id'] ?? '';
                      return _PlaceholderScreen(title: 'Budget $id');
                    },
                  ),
                ],
              ),
            ],
          ),

          // Tab 4: Insights
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: RouteNames.insightsPath,
                name: RouteNames.insights,
                builder: (context, state) => const InsightsScreen(),
              ),
            ],
          ),
        ],
      ),

      // Modal flows
      GoRoute(
        path: RouteNames.reviewQueuePath,
        name: RouteNames.reviewQueue,
        builder: (context, state) => const ReviewQueueScreen(),
      ),
      GoRoute(
        path: RouteNames.smsPermissionPath,
        name: RouteNames.smsPermission,
        builder: (context, state) => const SmsPermissionScreen(),
      ),
      GoRoute(
        path: RouteNames.manualSmsPath,
        name: RouteNames.manualSms,
        builder: (context, state) => const ManualSmsScreen(),
      ),
    ],
  );
}

/// Bottom navigation shell wrapping the 4 main tabs.
class _MainShell extends StatelessWidget {
  const _MainShell({required this.navigationShell});

  final StatefulNavigationShell navigationShell;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: navigationShell,
      bottomNavigationBar: NavigationBar(
        selectedIndex: navigationShell.currentIndex,
        onDestinationSelected: (index) {
          navigationShell.goBranch(
            index,
            initialLocation: index == navigationShell.currentIndex,
          );
        },
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home),
            label: 'Home',
          ),
          NavigationDestination(
            icon: Icon(Icons.list_outlined),
            selectedIcon: Icon(Icons.list),
            label: 'Transactions',
          ),
          NavigationDestination(
            icon: Icon(Icons.pie_chart_outline),
            selectedIcon: Icon(Icons.pie_chart),
            label: 'Budgets',
          ),
          NavigationDestination(
            icon: Icon(Icons.trending_up_outlined),
            selectedIcon: Icon(Icons.trending_up),
            label: 'Insights',
          ),
        ],
      ),
    );
  }
}
