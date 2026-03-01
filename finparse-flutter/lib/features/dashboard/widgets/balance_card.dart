import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../core/utils/currency_formatter.dart';

/// Large balance display card with teal accent underline.
///
/// Shows total balance with a subtle gradient overlay and
/// income/expense summary below.
class BalanceCard extends StatelessWidget {
  /// Create a balance card.
  const BalanceCard({
    super.key,
    required this.balance,
    required this.income,
    required this.expense,
    this.accountLabel = 'Total Balance',
  });

  /// Current total balance.
  final double balance;

  /// Income this period.
  final double income;

  /// Expense this period.
  final double expense;

  /// Label above the balance number.
  final String accountLabel;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: AppSpacing.lg),
      padding: const EdgeInsets.all(AppSpacing.xl),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(AppSpacing.radiusCard),
        border: Border.all(color: AppColors.border, width: 0.5),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            AppColors.surface,
            Color(0xFF0F1A17), // Subtle teal tint
          ],
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(accountLabel, style: AppTypography.labelMedium),
          const SizedBox(height: AppSpacing.sm),

          // Balance amount
          Text(
            CurrencyFormatter.formatINR(balance),
            style: AppTypography.numberLarge,
          ),

          // Teal accent underline
          Container(
            margin: const EdgeInsets.only(top: AppSpacing.sm),
            width: 40,
            height: 3,
            decoration: BoxDecoration(
              color: AppColors.accent,
              borderRadius: BorderRadius.circular(2),
            ),
          ),

          const SizedBox(height: AppSpacing.xl),

          // Income / Expense row
          Row(
            children: [
              _StatItem(
                label: 'Income',
                amount: income,
                color: AppColors.credit,
                icon: Icons.arrow_downward,
              ),
              const SizedBox(width: AppSpacing.xl),
              _StatItem(
                label: 'Expense',
                amount: expense,
                color: AppColors.debit,
                icon: Icons.arrow_upward,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _StatItem extends StatelessWidget {
  const _StatItem({
    required this.label,
    required this.amount,
    required this.color,
    required this.icon,
  });

  final String label;
  final double amount;
  final Color color;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Row(
        children: [
          Container(
            width: 32,
            height: 32,
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.15),
              borderRadius: BorderRadius.circular(AppSpacing.radiusSmall),
            ),
            child: Icon(icon, size: 16, color: color),
          ),
          const SizedBox(width: AppSpacing.sm),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: AppTypography.labelSmall),
              const SizedBox(height: 2),
              Text(
                CurrencyFormatter.formatCompact(amount),
                style: AppTypography.numberSmall.copyWith(color: color),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
