import 'package:flutter/material.dart';
import 'package:shimmer/shimmer.dart';

import '../../core/theme/app_colors.dart';
import '../../core/theme/app_spacing.dart';

/// Shimmer skeleton loading widget — used everywhere instead of spinners.
///
/// Provides pre-built shimmer patterns for common UI layouts.
class LoadingShimmer extends StatelessWidget {
  /// Create a shimmer loading placeholder.
  const LoadingShimmer({
    super.key,
    this.width,
    this.height = 16,
    this.borderRadius,
  });

  /// Width of the shimmer box (null = full width).
  final double? width;

  /// Height of the shimmer box.
  final double height;

  /// Border radius override.
  final double? borderRadius;

  @override
  Widget build(BuildContext context) {
    return Shimmer.fromColors(
      baseColor: AppColors.surface,
      highlightColor: AppColors.surfaceVariant,
      child: Container(
        width: width,
        height: height,
        decoration: BoxDecoration(
          color: AppColors.surface,
          borderRadius: BorderRadius.circular(
            borderRadius ?? AppSpacing.radiusSmall,
          ),
        ),
      ),
    );
  }

  /// Shimmer placeholder for a transaction list.
  static Widget transactionList({int count = 5}) {
    return Column(
      children: List.generate(
        count,
        (i) => Padding(
          padding: const EdgeInsets.symmetric(
            horizontal: AppSpacing.lg,
            vertical: AppSpacing.sm,
          ),
          child: Row(
            children: [
              const LoadingShimmer(width: 40, height: 40, borderRadius: 20),
              const SizedBox(width: AppSpacing.md),
              const Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    LoadingShimmer(width: 120, height: 14),
                    SizedBox(height: AppSpacing.xs),
                    LoadingShimmer(width: 80, height: 12),
                  ],
                ),
              ),
              const LoadingShimmer(width: 70, height: 16),
            ],
          ),
        ),
      ),
    );
  }

  /// Shimmer placeholder for a card.
  static Widget card() {
    return const Padding(
      padding: EdgeInsets.all(AppSpacing.lg),
      child: LoadingShimmer(height: 120, borderRadius: 20),
    );
  }
}
