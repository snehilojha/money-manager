import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../widgets/balance_card.dart';
import '../widgets/quick_stats_row.dart';
import '../widgets/spending_ring.dart';

/// Main dashboard screen — first tab in bottom nav.
///
/// Shows balance card, spending ring, quick stats, and recent transactions.
class DashboardScreen extends StatelessWidget {
  /// Create the dashboard screen.
  const DashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    // TODO: Replace with real data from Riverpod providers
    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        child: CustomScrollView(
          slivers: [
            // App bar
            SliverAppBar(
              floating: true,
              title: Text('FinParse', style: AppTypography.displaySmall),
              actions: [
                IconButton(
                  icon: const Icon(Icons.notifications_outlined),
                  onPressed: () {
                    // TODO: Navigate to notifications
                  },
                ),
              ],
            ),

            // Content
            SliverToBoxAdapter(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const SizedBox(height: AppSpacing.lg),

                  // Balance card
                  const BalanceCard(
                    balance: 45230.50,
                    income: 85000.00,
                    expense: 39769.50,
                  ),
                  const SizedBox(height: AppSpacing.xl),

                  // Quick stats
                  const QuickStatsRow(
                    income: 85000.00,
                    expense: 39769.50,
                    net: 45230.50,
                  ),
                  const SizedBox(height: AppSpacing.xl),

                  // Spending ring + budget overview
                  Padding(
                    padding: const EdgeInsets.symmetric(
                      horizontal: AppSpacing.lg,
                    ),
                    child: Row(
                      children: [
                        const SpendingRing(
                          spent: 39769.50,
                          budget: 50000.00,
                        ),
                        const SizedBox(width: AppSpacing.xl),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Monthly Budget',
                                style: AppTypography.labelMedium,
                              ),
                              const SizedBox(height: AppSpacing.xs),
                              Text(
                                '₹10,230 remaining',
                                style: AppTypography.numberMedium.copyWith(
                                  color: AppColors.credit,
                                ),
                              ),
                              const SizedBox(height: AppSpacing.sm),
                              Text(
                                '18 days left this month',
                                style: AppTypography.bodySmall,
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: AppSpacing.xxl),

                  // Recent transactions header
                  Padding(
                    padding: const EdgeInsets.symmetric(
                      horizontal: AppSpacing.lg,
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Recent Transactions',
                          style: AppTypography.displaySmall,
                        ),
                        TextButton(
                          onPressed: () {
                            // TODO: Navigate to transactions tab
                          },
                          child: const Text('See All'),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: AppSpacing.sm),

                  // Placeholder transactions list
                  _buildRecentTransactions(),
                  const SizedBox(height: AppSpacing.xxxl),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRecentTransactions() {
    // TODO: Replace with real data from provider
    final transactions = [
      _TxnItem('Swiggy', 'Food & Delivery', 450.00, 'debit', '2:30 PM'),
      _TxnItem('Salary', 'Income', 85000.00, 'credit', 'Yesterday'),
      _TxnItem('Netflix', 'Subscriptions', 649.00, 'debit', 'Yesterday'),
      _TxnItem('Amazon', 'Shopping', 2499.00, 'debit', 'Mon'),
      _TxnItem('Uber', 'Transport', 320.00, 'debit', 'Mon'),
    ];

    return Column(
      children: transactions.map((txn) {
        final isCredit = txn.type == 'credit';
        return ListTile(
          contentPadding: const EdgeInsets.symmetric(
            horizontal: AppSpacing.lg,
            vertical: AppSpacing.xs,
          ),
          leading: Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: isCredit
                  ? AppColors.credit.withValues(alpha: 0.1)
                  : AppColors.debit.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(AppSpacing.radiusSmall),
            ),
            child: Icon(
              isCredit ? Icons.arrow_downward : Icons.arrow_upward,
              color: isCredit ? AppColors.credit : AppColors.debit,
              size: 20,
            ),
          ),
          title: Text(txn.merchant, style: AppTypography.bodyLarge),
          subtitle: Text(
            '${txn.category} · ${txn.time}',
            style: AppTypography.bodySmall,
          ),
          trailing: Text(
            '${isCredit ? '+' : '-'}₹${txn.amount.toStringAsFixed(0)}',
            style: AppTypography.numberMedium.copyWith(
              color: isCredit ? AppColors.credit : AppColors.debit,
            ),
          ),
        );
      }).toList(),
    );
  }
}

class _TxnItem {
  const _TxnItem(
    this.merchant,
    this.category,
    this.amount,
    this.type,
    this.time,
  );

  final String merchant;
  final String category;
  final double amount;
  final String type;
  final String time;
}
