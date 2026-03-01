import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../core/utils/currency_formatter.dart';

/// Income / Expense / Net this month row of quick stats.
class QuickStatsRow extends StatelessWidget {
  /// Create a quick stats row.
  const QuickStatsRow({
    super.key,
    required this.income,
    required this.expense,
    required this.net,
  });

  /// Total income this month.
  final double income;

  /// Total expense this month.
  final double expense;

  /// Net (income - expense).
  final double net;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: AppSpacing.lg),
      child: Row(
        children: [
          _StatCard(
            label: 'Income',
            amount: income,
            color: AppColors.credit,
          ),
          const SizedBox(width: AppSpacing.sm),
          _StatCard(
            label: 'Expense',
            amount: expense,
            color: AppColors.debit,
          ),
          const SizedBox(width: AppSpacing.sm),
          _StatCard(
            label: 'Net',
            amount: net,
            color: net >= 0 ? AppColors.credit : AppColors.debit,
          ),
        ],
      ),
    );
  }
}

class _StatCard extends StatelessWidget {
  const _StatCard({
    required this.label,
    required this.amount,
    required this.color,
  });

  final String label;
  final double amount;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(AppSpacing.md),
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(AppSpacing.radiusMedium),
          border: Border.all(color: AppColors.border, width: 0.5),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: AppTypography.labelSmall),
            const SizedBox(height: AppSpacing.xs),
            Text(
              CurrencyFormatter.formatCompact(amount),
              style: AppTypography.numberSmall.copyWith(color: color),
            ),
          ],
        ),
      ),
    );
  }
}
