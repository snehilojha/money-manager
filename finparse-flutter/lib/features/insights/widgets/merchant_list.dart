import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../core/utils/currency_formatter.dart';

/// Top merchants ranked by spending amount.
class MerchantList extends StatelessWidget {
  /// Create a merchant list.
  const MerchantList({super.key, required this.merchants});

  /// List of merchant data maps with keys: merchant, total, count.
  final List<Map<String, dynamic>> merchants;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Top Merchants', style: AppTypography.displaySmall),
        const SizedBox(height: AppSpacing.md),
        ...merchants.asMap().entries.map((entry) {
          final index = entry.key;
          final m = entry.value;
          final merchant = m['merchant'] as String;
          final total = (m['total'] as num).toDouble();
          final count = m['count'] as int;

          return Container(
            margin: const EdgeInsets.only(bottom: AppSpacing.sm),
            padding: const EdgeInsets.all(AppSpacing.md),
            decoration: BoxDecoration(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(AppSpacing.radiusMedium),
              border: Border.all(color: AppColors.border, width: 0.5),
            ),
            child: Row(
              children: [
                // Rank number
                SizedBox(
                  width: 28,
                  child: Text(
                    '#${index + 1}',
                    style: AppTypography.numberSmall.copyWith(
                      color: AppColors.accent,
                    ),
                  ),
                ),
                const SizedBox(width: AppSpacing.sm),

                // Merchant info
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(merchant, style: AppTypography.bodyLarge),
                      Text(
                        '$count transactions',
                        style: AppTypography.bodySmall,
                      ),
                    ],
                  ),
                ),

                // Total amount
                Text(
                  CurrencyFormatter.formatCompact(total),
                  style: AppTypography.numberMedium.copyWith(
                    color: AppColors.debit,
                  ),
                ),
              ],
            ),
          );
        }),
      ],
    );
  }
}
