import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../core/utils/currency_formatter.dart';

/// Transaction detail screen — shows full parsed data and raw SMS.
///
/// Accessible from dashboard or transaction list via tap on a tile.
class TransactionDetailScreen extends StatelessWidget {
  /// Create with a transaction ID.
  const TransactionDetailScreen({super.key, required this.transactionId});

  /// Transaction UUID from the route parameter.
  final String transactionId;

  @override
  Widget build(BuildContext context) {
    // TODO: Replace with real data from provider
    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(title: const Text('Transaction')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(AppSpacing.lg),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Amount hero
            Center(
              child: Column(
                children: [
                  Text(
                    '-${CurrencyFormatter.formatINR(2500.00)}',
                    style: AppTypography.numberLarge.copyWith(
                      color: AppColors.debit,
                    ),
                  ),
                  const SizedBox(height: AppSpacing.xs),
                  Text('Swiggy', style: AppTypography.displaySmall),
                  const SizedBox(height: AppSpacing.xs),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: AppSpacing.md,
                      vertical: AppSpacing.xs,
                    ),
                    decoration: BoxDecoration(
                      color: AppColors.debit.withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(
                        AppSpacing.radiusSmall,
                      ),
                    ),
                    child: Text(
                      'Debit',
                      style: AppTypography.labelSmall.copyWith(
                        color: AppColors.debit,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: AppSpacing.xxl),

            // Detail rows
            _DetailRow(label: 'Bank', value: 'HDFC'),
            _DetailRow(label: 'Account', value: 'XX1234'),
            _DetailRow(label: 'Category', value: 'Food & Delivery'),
            _DetailRow(label: 'Date', value: '15 Jan 2025, 2:30 PM'),
            _DetailRow(label: 'Reference', value: '501234567890'),
            _DetailRow(label: 'Balance After', value: '₹45,230.50'),
            _DetailRow(label: 'Confidence', value: '95%'),
            const SizedBox(height: AppSpacing.xxl),

            // Raw SMS section
            Text('Original SMS', style: AppTypography.displaySmall),
            const SizedBox(height: AppSpacing.sm),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(AppSpacing.lg),
              decoration: BoxDecoration(
                color: AppColors.surfaceVariant,
                borderRadius: BorderRadius.circular(AppSpacing.radiusMedium),
                border: Border.all(color: AppColors.border, width: 0.5),
              ),
              child: Text(
                'Rs.2500.00 debited from A/c **1234 on 15-01-25 to VPA '
                'swiggy@icici (UPI Ref No 501234567890). If not done by u, '
                'call 1800202333.',
                style: AppTypography.bodyMedium.copyWith(
                  fontFamily: 'JetBrainsMono',
                  fontSize: 13,
                  height: 1.6,
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.xxxl),
          ],
        ),
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  const _DetailRow({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: AppSpacing.sm),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: AppTypography.bodyMedium),
          Text(value, style: AppTypography.bodyLarge),
        ],
      ),
    );
  }
}
