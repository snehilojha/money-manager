import 'package:flutter/material.dart';

import 'core/router/app_router.dart';
import 'core/theme/app_theme.dart';

/// Root MaterialApp widget with router and theme.
///
/// This is the top-level widget that configures routing,
/// theming, and global app behavior.
class FinParseApp extends StatelessWidget {
  /// Create the app with authentication state.
  const FinParseApp({super.key, required this.isAuthenticated});

  /// Whether the user is currently authenticated.
  final bool isAuthenticated;

  @override
  Widget build(BuildContext context) {
    final router = buildAppRouter(isAuthenticated: isAuthenticated);

    return MaterialApp.router(
      title: 'FinParse',
      theme: buildAppTheme(),
      routerConfig: router,
      debugShowCheckedModeBanner: false,
    );
  }
}
