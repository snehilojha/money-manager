import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';
import '../widgets/merchant_list.dart';
import '../widgets/spend_heatmap.dart';

/// Insights screen — fourth tab in bottom nav.
///
/// Shows spend heatmap, income vs expense trends, and merchant rankings.
class InsightsScreen extends StatelessWidget {
  /// Create the insights screen.
  const InsightsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        child: CustomScrollView(
          slivers: [
            SliverAppBar(
              floating: true,
              title: Text('Insights', style: AppTypography.displaySmall),
            ),
            SliverToBoxAdapter(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.lg),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Period selector
                    _PeriodSelector(),
                    const SizedBox(height: AppSpacing.xl),

                    // Spend heatmap
                    Text('Spending Activity',
                        style: AppTypography.displaySmall),
                    const SizedBox(height: AppSpacing.md),
                    SpendHeatmap(
                      data: _placeholderHeatmapData(),
                      onDayTap: (date, amount) {
                        // TODO: Show day breakdown bottom sheet
                      },
                    ),
                    const SizedBox(height: AppSpacing.xxl),

                    // Income vs Expense summary
                    _TrendSummary(),
                    const SizedBox(height: AppSpacing.xxl),

                    // Top merchants
                    MerchantList(
                      merchants: _placeholderMerchants(),
                    ),
                    const SizedBox(height: AppSpacing.xxxl),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Map<String, double> _placeholderHeatmapData() {
    final data = <String, double>{};
    final now = DateTime.now();
    for (var i = 0; i < 84; i++) {
      final day = now.subtract(Duration(days: i));
      final key =
          '${day.year}-${day.month.toString().padLeft(2, '0')}-${day.day.toString().padLeft(2, '0')}';
      // Pseudo-random spend amounts for demo
      data[key] = (i * 37 % 5000).toDouble();
    }
    return data;
  }

  List<Map<String, dynamic>> _placeholderMerchants() {
    return [
      {'merchant': 'Swiggy', 'total': 4500, 'count': 12},
      {'merchant': 'Amazon', 'total': 3200, 'count': 5},
      {'merchant': 'Uber', 'total': 2800, 'count': 18},
      {'merchant': 'Netflix', 'total': 649, 'count': 1},
      {'merchant': 'Zomato', 'total': 2100, 'count': 8},
    ];
  }
}

class _PeriodSelector extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Row(
      children: ['7D', '30D', '90D', '12M'].map((period) {
        final selected = period == '30D';
        return Padding(
          padding: const EdgeInsets.only(right: AppSpacing.sm),
          child: ChoiceChip(
            label: Text(period),
            selected: selected,
            selectedColor: AppColors.accent,
            labelStyle: TextStyle(
              color: selected ? AppColors.black : AppColors.textSecondary,
              fontWeight: FontWeight.w500,
              fontSize: 13,
            ),
            side: BorderSide(
              color: selected ? AppColors.accent : AppColors.border,
            ),
            onSelected: (_) {
              // TODO: Update period filter
            },
          ),
        );
      }).toList(),
    );
  }
}

class _TrendSummary extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(AppSpacing.lg),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(AppSpacing.radiusCard),
        border: Border.all(color: AppColors.border, width: 0.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('This Month', style: AppTypography.labelMedium),
          const SizedBox(height: AppSpacing.md),
          Row(
            children: [
              Expanded(
                child: _TrendItem(
                  label: 'Income',
                  amount: '₹85,000',
                  change: '+12%',
                  isPositive: true,
                ),
              ),
              const SizedBox(width: AppSpacing.lg),
              Expanded(
                child: _TrendItem(
                  label: 'Expense',
                  amount: '₹39,770',
                  change: '-5%',
                  isPositive: true,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _TrendItem extends StatelessWidget {
  const _TrendItem({
    required this.label,
    required this.amount,
    required this.change,
    required this.isPositive,
  });

  final String label;
  final String amount;
  final String change;
  final bool isPositive;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: AppTypography.bodySmall),
        const SizedBox(height: AppSpacing.xs),
        Text(amount, style: AppTypography.numberMedium),
        const SizedBox(height: AppSpacing.xs),
        Row(
          children: [
            Icon(
              isPositive ? Icons.trending_up : Icons.trending_down,
              size: 14,
              color: isPositive ? AppColors.credit : AppColors.debit,
            ),
            const SizedBox(width: 4),
            Text(
              change,
              style: AppTypography.labelSmall.copyWith(
                color: isPositive ? AppColors.credit : AppColors.debit,
              ),
            ),
            Text(' vs last month', style: AppTypography.labelSmall),
          ],
        ),
      ],
    );
  }
}
