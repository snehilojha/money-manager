import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../core/utils/currency_formatter.dart';

/// Animated budget progress bar with color interpolation.
///
/// Color shifts: green → amber → red based on percent used.
class BudgetProgressBar extends StatelessWidget {
  /// Create a budget progress bar.
  const BudgetProgressBar({
    super.key,
    required this.categoryName,
    required this.spent,
    required this.budget,
    required this.categoryIcon,
    this.onTap,
  });

  /// Category display name.
  final String categoryName;

  /// Amount spent in current period.
  final double spent;

  /// Budget limit amount.
  final double budget;

  /// Category emoji icon.
  final String categoryIcon;

  /// Tap handler for navigation to detail.
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final percent = budget > 0 ? (spent / budget).clamp(0.0, 1.5) : 0.0;
    final percentInt = (percent * 100).round();
    final color = _colorForPercent(percent);
    final remaining = (budget - spent).clamp(0.0, double.infinity);

    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(AppSpacing.lg),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppSpacing.radiusCard),
          border: Border.all(color: AppColors.border, width: 0.5),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Header row
            Row(
              children: [
                Text(categoryIcon, style: const TextStyle(fontSize: 20)),
                const SizedBox(width: AppSpacing.sm),
                Expanded(
                  child: Text(categoryName, style: AppTypography.bodyLarge),
                ),
                Text(
                  '$percentInt%',
                  style: AppTypography.numberSmall.copyWith(color: color),
                ),
              ],
            ),
            const SizedBox(height: AppSpacing.md),

            // Progress bar
            TweenAnimationBuilder<double>(
              tween: Tween(begin: 0, end: percent.clamp(0.0, 1.0)),
              duration: const Duration(milliseconds: 600),
              curve: Curves.easeOutCubic,
              builder: (context, value, child) {
                return ClipRRect(
                  borderRadius:
                      BorderRadius.circular(AppSpacing.radiusSmall),
                  child: LinearProgressIndicator(
                    value: value,
                    minHeight: 8,
                    backgroundColor: AppColors.surfaceVariant,
                    valueColor: AlwaysStoppedAnimation<Color>(color),
                  ),
                );
              },
            ),
            const SizedBox(height: AppSpacing.sm),

            // Spent / remaining row
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  '${CurrencyFormatter.formatCompact(spent)} spent',
                  style: AppTypography.bodySmall,
                ),
                Text(
                  '${CurrencyFormatter.formatCompact(remaining)} left',
                  style: AppTypography.bodySmall.copyWith(color: color),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Color _colorForPercent(double percent) {
    if (percent <= 0.5) return AppColors.credit;
    if (percent <= 0.8) return AppColors.warning;
    return AppColors.debit;
  }
}
