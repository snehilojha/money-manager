import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../shared/widgets/empty_state.dart';
import '../widgets/transaction_tile.dart';

/// Transaction list screen — second tab in bottom nav.
///
/// Shows grouped-by-date transactions with filter bar.
class TransactionListScreen extends StatelessWidget {
  /// Create the transaction list screen.
  const TransactionListScreen({super.key});

  @override
  Widget build(BuildContext context) {
    // TODO: Replace with real data from Riverpod providers
    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        child: CustomScrollView(
          slivers: [
            // App bar with search
            SliverAppBar(
              floating: true,
              title: Text('Transactions', style: AppTypography.displaySmall),
              actions: [
                IconButton(
                  icon: const Icon(Icons.search),
                  onPressed: () {
                    // TODO: Open search
                  },
                ),
                IconButton(
                  icon: const Icon(Icons.filter_list),
                  onPressed: () {
                    // TODO: Open filter bottom sheet
                  },
                ),
              ],
            ),

            // Filter chips
            SliverToBoxAdapter(
              child: SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(
                  horizontal: AppSpacing.lg,
                  vertical: AppSpacing.sm,
                ),
                child: Row(
                  children: [
                    _FilterChip(label: 'All', selected: true),
                    _FilterChip(label: 'Debit', selected: false),
                    _FilterChip(label: 'Credit', selected: false),
                    _FilterChip(label: 'Review', selected: false),
                  ],
                ),
              ),
            ),

            // Transaction list (placeholder data)
            SliverList(
              delegate: SliverChildBuilderDelegate(
                (context, index) {
                  final items = _placeholderTransactions();
                  if (items.isEmpty) {
                    return const EmptyState(
                      icon: Icons.receipt_long_outlined,
                      title: 'No transactions yet',
                      subtitle: 'Parse some SMS to see your transactions here',
                    );
                  }
                  if (index >= items.length) return null;
                  final txn = items[index];
                  return TransactionTile(
                    merchant: txn.merchant,
                    category: txn.category,
                    amount: txn.amount,
                    type: txn.type,
                    timestamp: txn.timestamp,
                    needsReview: txn.needsReview,
                    onTap: () {
                      // TODO: Navigate to detail
                    },
                  );
                },
                childCount: _placeholderTransactions().length,
              ),
            ),

            // Bottom spacing
            const SliverToBoxAdapter(
              child: SizedBox(height: AppSpacing.xxxl),
            ),
          ],
        ),
      ),
    );
  }

  List<_TxnData> _placeholderTransactions() {
    final now = DateTime.now();
    return [
      _TxnData('Swiggy', 'Food', 450, 'debit', now, false),
      _TxnData('Salary', 'Income', 85000, 'credit',
          now.subtract(const Duration(days: 1)), false),
      _TxnData('Netflix', 'Subs', 649, 'debit',
          now.subtract(const Duration(days: 1)), false),
      _TxnData('Unknown Merchant', 'Uncategorized', 1200, 'debit',
          now.subtract(const Duration(days: 2)), true),
      _TxnData('Amazon', 'Shopping', 2499, 'debit',
          now.subtract(const Duration(days: 3)), false),
      _TxnData('Uber', 'Transport', 320, 'debit',
          now.subtract(const Duration(days: 3)), false),
      _TxnData('Refund - Flipkart', 'Shopping', 1499, 'reversal',
          now.subtract(const Duration(days: 4)), false),
    ];
  }
}

class _TxnData {
  const _TxnData(this.merchant, this.category, this.amount, this.type,
      this.timestamp, this.needsReview);
  final String merchant;
  final String category;
  final double amount;
  final String type;
  final DateTime timestamp;
  final bool needsReview;
}

class _FilterChip extends StatelessWidget {
  const _FilterChip({required this.label, required this.selected});
  final String label;
  final bool selected;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(right: AppSpacing.sm),
      child: ChoiceChip(
        label: Text(label),
        selected: selected,
        selectedColor: AppColors.accent,
        labelStyle: TextStyle(
          color: selected ? AppColors.black : AppColors.textSecondary,
          fontWeight: FontWeight.w500,
        ),
        side: BorderSide(
          color: selected ? AppColors.accent : AppColors.border,
        ),
        onSelected: (_) {
          // TODO: Apply filter
        },
      ),
    );
  }
}
