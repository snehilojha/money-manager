import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../core/utils/currency_formatter.dart';
import '../../../shared/widgets/empty_state.dart';

/// Tinder-style swipe review queue for low-confidence transactions.
///
/// Swipe right = confirm parse is correct.
/// Swipe left = edit/correct the parsed data.
class ReviewQueueScreen extends StatefulWidget {
  /// Create the review queue screen.
  const ReviewQueueScreen({super.key});

  @override
  State<ReviewQueueScreen> createState() => _ReviewQueueScreenState();
}

class _ReviewQueueScreenState extends State<ReviewQueueScreen> {
  // TODO: Replace with real data from Riverpod provider
  final List<_ReviewItem> _items = [
    _ReviewItem('Unknown UPI', 1200.00, 'debit', 'HDFC', 0.62, 'XX1234',
        'Rs.1200 debited from A/c **1234 on 15-01-25'),
    _ReviewItem('PHONEPE', 500.00, 'debit', 'SBI', 0.58, 'XX5678',
        'Rs 500.00 debited from A/c XX5678 for PHONEPE'),
    _ReviewItem('NEFT-UNKNOWN', 25000.00, 'credit', 'ICICI', 0.65, 'XX9876',
        'Rs.25000.00 credited to ICICI Bank Acct XX9876'),
  ];

  int _currentIndex = 0;

  void _onSwipeRight() {
    // Confirm parse is correct
    if (_currentIndex < _items.length) {
      setState(() => _currentIndex++);
    }
  }

  void _onSwipeLeft() {
    // Open edit sheet for corrections
    if (_currentIndex < _items.length) {
      setState(() => _currentIndex++);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        title: Text(
          'Review Queue (${_items.length - _currentIndex})',
          style: AppTypography.displaySmall,
        ),
      ),
      body: _currentIndex >= _items.length
          ? const EmptyState(
              icon: Icons.check_circle_outline,
              title: 'All caught up!',
              subtitle: 'No more transactions to review',
            )
          : _buildCardStack(),
    );
  }

  Widget _buildCardStack() {
    final item = _items[_currentIndex];

    return Padding(
      padding: const EdgeInsets.all(AppSpacing.lg),
      child: Column(
        children: [
          // Swipe hint
          Text(
            '← Edit · Confirm →',
            style: AppTypography.bodySmall.copyWith(color: AppColors.accent),
          ),
          const SizedBox(height: AppSpacing.lg),

          // Review card
          Expanded(
            child: Dismissible(
              key: ValueKey(_currentIndex),
              onDismissed: (direction) {
                if (direction == DismissDirection.startToEnd) {
                  _onSwipeRight();
                } else {
                  _onSwipeLeft();
                }
              },
              background: Container(
                alignment: Alignment.centerLeft,
                padding: const EdgeInsets.only(left: AppSpacing.xxl),
                decoration: BoxDecoration(
                  color: AppColors.credit.withValues(alpha: 0.1),
                  borderRadius:
                      BorderRadius.circular(AppSpacing.radiusCard),
                ),
                child: const Icon(Icons.check, color: AppColors.credit, size: 48),
              ),
              secondaryBackground: Container(
                alignment: Alignment.centerRight,
                padding: const EdgeInsets.only(right: AppSpacing.xxl),
                decoration: BoxDecoration(
                  color: AppColors.warning.withValues(alpha: 0.1),
                  borderRadius:
                      BorderRadius.circular(AppSpacing.radiusCard),
                ),
                child: const Icon(Icons.edit, color: AppColors.warning, size: 48),
              ),
              child: Container(
                width: double.infinity,
                padding: const EdgeInsets.all(AppSpacing.xl),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius:
                      BorderRadius.circular(AppSpacing.radiusCard),
                  border: Border.all(color: AppColors.border, width: 0.5),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Confidence badge
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: AppSpacing.md,
                        vertical: AppSpacing.xs,
                      ),
                      decoration: BoxDecoration(
                        color: AppColors.warning.withValues(alpha: 0.15),
                        borderRadius:
                            BorderRadius.circular(AppSpacing.radiusSmall),
                      ),
                      child: Text(
                        'Confidence: ${(item.confidence * 100).round()}%',
                        style: AppTypography.labelSmall.copyWith(
                          color: AppColors.warning,
                        ),
                      ),
                    ),
                    const SizedBox(height: AppSpacing.xl),

                    // Amount
                    Center(
                      child: Text(
                        '${item.type == "credit" ? "+" : "-"}${CurrencyFormatter.formatINR(item.amount)}',
                        style: AppTypography.numberLarge.copyWith(
                          color: item.type == 'credit'
                              ? AppColors.credit
                              : AppColors.debit,
                        ),
                      ),
                    ),
                    const SizedBox(height: AppSpacing.sm),

                    // Merchant
                    Center(
                      child: Text(item.merchant,
                          style: AppTypography.displaySmall),
                    ),
                    const SizedBox(height: AppSpacing.xxl),

                    // Details
                    _DetailRow(label: 'Type', value: item.type),
                    _DetailRow(label: 'Bank', value: item.bank),
                    _DetailRow(label: 'Account', value: item.account),
                    const SizedBox(height: AppSpacing.xl),

                    // Raw SMS
                    Text('Raw SMS', style: AppTypography.labelMedium),
                    const SizedBox(height: AppSpacing.sm),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(AppSpacing.md),
                      decoration: BoxDecoration(
                        color: AppColors.surfaceVariant,
                        borderRadius:
                            BorderRadius.circular(AppSpacing.radiusSmall),
                      ),
                      child: Text(
                        item.rawSms,
                        style: AppTypography.bodySmall.copyWith(
                          fontFamily: 'JetBrainsMono',
                          fontSize: 12,
                          height: 1.5,
                        ),
                      ),
                    ),

                    const Spacer(),

                    // Action buttons
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                      children: [
                        _ActionButton(
                          icon: Icons.edit,
                          label: 'Edit',
                          color: AppColors.warning,
                          onTap: _onSwipeLeft,
                        ),
                        _ActionButton(
                          icon: Icons.check,
                          label: 'Confirm',
                          color: AppColors.credit,
                          onTap: _onSwipeRight,
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _ReviewItem {
  const _ReviewItem(this.merchant, this.amount, this.type, this.bank,
      this.confidence, this.account, this.rawSms);
  final String merchant;
  final double amount;
  final String type;
  final String bank;
  final double confidence;
  final String account;
  final String rawSms;
}

class _DetailRow extends StatelessWidget {
  const _DetailRow({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: AppSpacing.xs),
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

class _ActionButton extends StatelessWidget {
  const _ActionButton({
    required this.icon,
    required this.label,
    required this.color,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Column(
        children: [
          Container(
            width: 56,
            height: 56,
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.15),
              shape: BoxShape.circle,
            ),
            child: Icon(icon, color: color, size: 28),
          ),
          const SizedBox(height: AppSpacing.xs),
          Text(label, style: AppTypography.labelSmall.copyWith(color: color)),
        ],
      ),
    );
  }
}
