import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';

/// GitHub-style calendar heatmap for spending density.
///
/// Teal intensity scale — darker = more spending that day.
/// Tap a cell to see day breakdown.
class SpendHeatmap extends StatelessWidget {
  /// Create a spend heatmap.
  const SpendHeatmap({
    super.key,
    required this.data,
    this.onDayTap,
  });

  /// Map of date string ("YYYY-MM-DD") → spending amount.
  final Map<String, double> data;

  /// Callback when a day cell is tapped.
  final void Function(String date, double amount)? onDayTap;

  @override
  Widget build(BuildContext context) {
    final maxAmount = data.values.fold<double>(
      0,
      (max, v) => v > max ? v : max,
    );

    // Generate last 12 weeks of dates
    final today = DateTime.now();
    final startDate = today.subtract(const Duration(days: 84));
    final weeks = <List<DateTime>>[];

    var current = startDate;
    // Align to Monday
    current = current.subtract(Duration(days: current.weekday - 1));

    while (current.isBefore(today.add(const Duration(days: 1)))) {
      final week = <DateTime>[];
      for (var d = 0; d < 7; d++) {
        week.add(current.add(Duration(days: d)));
      }
      weeks.add(week);
      current = current.add(const Duration(days: 7));
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Day labels
        Row(
          children: [
            const SizedBox(width: 24),
            ...['M', '', 'W', '', 'F', '', 'S'].map(
              (label) => SizedBox(
                width: 14,
                child: Text(
                  label,
                  style: AppTypography.labelSmall.copyWith(fontSize: 9),
                  textAlign: TextAlign.center,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: AppSpacing.xs),

        // Heatmap grid
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: weeks.map((week) {
              return Column(
                children: week.map((day) {
                  final key =
                      '${day.year}-${day.month.toString().padLeft(2, '0')}-${day.day.toString().padLeft(2, '0')}';
                  final amount = data[key] ?? 0;
                  final intensity = maxAmount > 0
                      ? (amount / maxAmount).clamp(0.0, 1.0)
                      : 0.0;

                  return GestureDetector(
                    onTap: () => onDayTap?.call(key, amount),
                    child: Container(
                      width: 12,
                      height: 12,
                      margin: const EdgeInsets.all(1),
                      decoration: BoxDecoration(
                        color: _colorForIntensity(intensity),
                        borderRadius: BorderRadius.circular(2),
                      ),
                    ),
                  );
                }).toList(),
              );
            }).toList(),
          ),
        ),

        const SizedBox(height: AppSpacing.sm),

        // Legend
        Row(
          mainAxisAlignment: MainAxisAlignment.end,
          children: [
            Text('Less', style: AppTypography.labelSmall),
            const SizedBox(width: AppSpacing.xs),
            ...[0.0, 0.25, 0.5, 0.75, 1.0].map(
              (i) => Container(
                width: 12,
                height: 12,
                margin: const EdgeInsets.symmetric(horizontal: 1),
                decoration: BoxDecoration(
                  color: _colorForIntensity(i),
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
            const SizedBox(width: AppSpacing.xs),
            Text('More', style: AppTypography.labelSmall),
          ],
        ),
      ],
    );
  }

  Color _colorForIntensity(double intensity) {
    if (intensity <= 0) return AppColors.surfaceVariant;
    if (intensity <= 0.25) return AppColors.accent.withValues(alpha: 0.2);
    if (intensity <= 0.5) return AppColors.accent.withValues(alpha: 0.4);
    if (intensity <= 0.75) return AppColors.accent.withValues(alpha: 0.7);
    return AppColors.accent;
  }
}
