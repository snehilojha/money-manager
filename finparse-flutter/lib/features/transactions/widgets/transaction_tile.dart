import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../core/utils/date_formatter.dart';

/// Single transaction list item with merchant, category, amount, and time.
///
/// Supports swipe-to-delete with confirmation. Color-coded by type.
class TransactionTile extends StatelessWidget {
  /// Create a transaction tile.
  const TransactionTile({
    super.key,
    required this.merchant,
    required this.category,
    required this.amount,
    required this.type,
    required this.timestamp,
    this.needsReview = false,
    this.onTap,
    this.onDismissed,
  });

  /// Merchant or payee name.
  final String merchant;

  /// Category label.
  final String category;

  /// Transaction amount.
  final double amount;

  /// Transaction type: "credit", "debit", "reversal", "transfer".
  final String type;

  /// When the transaction occurred.
  final DateTime timestamp;

  /// Whether this transaction needs user review.
  final bool needsReview;

  /// Tap handler for navigation to detail.
  final VoidCallback? onTap;

  /// Swipe dismiss handler for soft-delete.
  final VoidCallback? onDismissed;

  @override
  Widget build(BuildContext context) {
    final isCredit = type == 'credit' || type == 'reversal';
    final color = isCredit ? AppColors.credit : AppColors.debit;
    final sign = isCredit ? '+' : '-';

    Widget tile = InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(
          horizontal: AppSpacing.lg,
          vertical: AppSpacing.md,
        ),
        child: Row(
          children: [
            // Icon
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: color.withValues(alpha: 0.1),
                borderRadius: BorderRadius.circular(AppSpacing.radiusSmall),
              ),
              child: Icon(
                isCredit ? Icons.arrow_downward : Icons.arrow_upward,
                color: color,
                size: 20,
              ),
            ),
            const SizedBox(width: AppSpacing.md),

            // Merchant + category + time
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          merchant,
                          style: AppTypography.bodyLarge,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      if (needsReview)
                        Container(
                          margin: const EdgeInsets.only(left: AppSpacing.xs),
                          padding: const EdgeInsets.symmetric(
                            horizontal: AppSpacing.sm,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: AppColors.warning.withValues(alpha: 0.15),
                            borderRadius: BorderRadius.circular(
                              AppSpacing.radiusSmall,
                            ),
                          ),
                          child: Text(
                            'Review',
                            style: AppTypography.labelSmall.copyWith(
                              color: AppColors.warning,
                            ),
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 2),
                  Text(
                    '$category · ${DateFormatter.relative(timestamp)}',
                    style: AppTypography.bodySmall,
                  ),
                ],
              ),
            ),

            // Amount
            Text(
              '$sign${CurrencyFormatter.formatINR(amount)}',
              style: AppTypography.numberMedium.copyWith(color: color),
            ),
          ],
        ),
      ),
    );

    // Wrap with dismissible if delete handler provided
    if (onDismissed != null) {
      tile = Dismissible(
        key: ValueKey('$merchant-$amount-${timestamp.millisecondsSinceEpoch}'),
        direction: DismissDirection.endToStart,
        confirmDismiss: (_) => _confirmDelete(context),
        onDismissed: (_) => onDismissed!(),
        background: Container(
          alignment: Alignment.centerRight,
          padding: const EdgeInsets.only(right: AppSpacing.xl),
          color: AppColors.debit.withValues(alpha: 0.15),
          child: const Icon(Icons.delete_outline, color: AppColors.debit),
        ),
        child: tile,
      );
    }

    return tile;
  }

  Future<bool> _confirmDelete(BuildContext context) async {
    return await showDialog<bool>(
          context: context,
          builder: (ctx) => AlertDialog(
            title: const Text('Delete transaction?'),
            content: const Text('This action cannot be undone.'),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(ctx).pop(false),
                child: const Text('Cancel'),
              ),
              TextButton(
                onPressed: () => Navigator.of(ctx).pop(true),
                style: TextButton.styleFrom(foregroundColor: AppColors.debit),
                child: const Text('Delete'),
              ),
            ],
          ),
        ) ??
        false;
  }
}
