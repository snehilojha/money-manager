import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../../../shared/widgets/empty_state.dart';
import '../widgets/budget_progress_bar.dart';

/// Budgets list screen — third tab in bottom nav.
///
/// Shows all active budgets with progress bars.
class BudgetsScreen extends StatelessWidget {
  /// Create the budgets screen.
  const BudgetsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    // TODO: Replace with real data from Riverpod providers
    final budgets = _placeholderBudgets();

    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        child: CustomScrollView(
          slivers: [
            SliverAppBar(
              floating: true,
              title: Text('Budgets', style: AppTypography.displaySmall),
              actions: [
                IconButton(
                  icon: const Icon(Icons.add),
                  onPressed: () {
                    // TODO: Open create budget bottom sheet
                  },
                ),
              ],
            ),
            if (budgets.isEmpty)
              const SliverFillRemaining(
                child: EmptyState(
                  icon: Icons.pie_chart_outline,
                  title: 'No budgets yet',
                  subtitle: 'Create a budget to start tracking your spending',
                  actionLabel: 'Create Budget',
                ),
              )
            else
              SliverPadding(
                padding: const EdgeInsets.all(AppSpacing.lg),
                sliver: SliverList(
                  delegate: SliverChildBuilderDelegate(
                    (context, index) {
                      final b = budgets[index];
                      return Padding(
                        padding: const EdgeInsets.only(
                          bottom: AppSpacing.md,
                        ),
                        child: BudgetProgressBar(
                          categoryName: b.category,
                          spent: b.spent,
                          budget: b.budget,
                          categoryIcon: b.icon,
                          onTap: () {
                            // TODO: Navigate to budget detail
                          },
                        ),
                      );
                    },
                    childCount: budgets.length,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  List<_BudgetData> _placeholderBudgets() {
    return [
      _BudgetData('Food & Delivery', '🍕', 12500, 15000),
      _BudgetData('Shopping', '🛍️', 8200, 10000),
      _BudgetData('Transport', '🚗', 3800, 5000),
      _BudgetData('Entertainment', '🎬', 1200, 2000),
      _BudgetData('Subscriptions', '📱', 1847, 2000),
    ];
  }
}

class _BudgetData {
  const _BudgetData(this.category, this.icon, this.spent, this.budget);
  final String category;
  final String icon;
  final double spent;
  final double budget;
}
