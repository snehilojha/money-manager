import 'dart:io';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/router/route_names.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';

/// SMS permission request screen — shown on first launch (Android).
///
/// On iOS, shows explanation and directs to manual paste flow.
class SmsPermissionScreen extends StatelessWidget {
  /// Create the SMS permission screen.
  const SmsPermissionScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final isAndroid = Platform.isAndroid;

    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.xl),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Spacer(),

              // Icon
              Container(
                width: 100,
                height: 100,
                decoration: BoxDecoration(
                  color: AppColors.accentMuted,
                  borderRadius: BorderRadius.circular(AppSpacing.radiusLarge),
                ),
                child: const Icon(
                  Icons.sms_outlined,
                  size: 48,
                  color: AppColors.accent,
                ),
              ),
              const SizedBox(height: AppSpacing.xxl),

              // Title
              Text(
                isAndroid
                    ? 'Read your bank SMS'
                    : 'Add your bank SMS',
                style: AppTypography.displayMedium,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: AppSpacing.md),

              // Description
              Text(
                isAndroid
                    ? 'FinParse needs SMS permission to automatically read '
                        'and parse your bank messages. We only read bank SMS — '
                        'never personal messages.'
                    : 'Apple doesn\'t allow apps to read SMS directly. '
                        'You can paste bank SMS messages manually and we\'ll '
                        'parse them instantly. It\'s quick and private.',
                style: AppTypography.bodyMedium,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: AppSpacing.xxl),

              // Privacy note
              Container(
                padding: const EdgeInsets.all(AppSpacing.lg),
                decoration: BoxDecoration(
                  color: AppColors.surfaceVariant,
                  borderRadius: BorderRadius.circular(AppSpacing.radiusMedium),
                ),
                child: Row(
                  children: [
                    const Icon(
                      Icons.shield_outlined,
                      color: AppColors.accent,
                      size: 24,
                    ),
                    const SizedBox(width: AppSpacing.md),
                    Expanded(
                      child: Text(
                        'Your SMS data is processed locally first. '
                        'Only financial data is sent to our servers, '
                        'encrypted in transit.',
                        style: AppTypography.bodySmall.copyWith(
                          color: AppColors.textSecondary,
                        ),
                      ),
                    ),
                  ],
                ),
              ),

              const Spacer(),

              // Primary action
              SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton(
                  onPressed: () {
                    if (isAndroid) {
                      // TODO: Request READ_SMS + RECEIVE_SMS permissions
                      context.go(RouteNames.dashboardPath);
                    } else {
                      context.go(RouteNames.manualSmsPath);
                    }
                  },
                  child: Text(
                    isAndroid ? 'Grant SMS Access' : 'Paste SMS Manually',
                  ),
                ),
              ),
              const SizedBox(height: AppSpacing.md),

              // Skip option
              TextButton(
                onPressed: () => context.go(RouteNames.dashboardPath),
                child: const Text('Skip for now'),
              ),
              const SizedBox(height: AppSpacing.lg),
            ],
          ),
        ),
      ),
    );
  }
}
