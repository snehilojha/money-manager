import 'package:flutter/material.dart';
import 'app_colors.dart';

/// Typography definitions for FinParse.
///
/// - Numbers: JetBrains Mono (all amounts, balances, percentages)
/// - Display: DM Sans Bold (large headings, balance card)
/// - Body: DM Sans (all UI text, labels, descriptions)
///
/// DECISION: Using DM Sans for both display and body to avoid loading
/// Clash Display as a third font. DM Sans Bold at large sizes achieves
/// a similar aesthetic. Swap to Clash Display later if needed.
abstract final class AppTypography {
  // --- Display (large headings) ---

  /// Hero balance display — large, bold
  static const TextStyle displayLarge = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 36,
    fontWeight: FontWeight.w700,
    color: AppColors.textPrimary,
    height: 1.2,
    letterSpacing: -0.5,
  );

  /// Section headings
  static const TextStyle displayMedium = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 24,
    fontWeight: FontWeight.w700,
    color: AppColors.textPrimary,
    height: 1.3,
  );

  /// Subsection headings
  static const TextStyle displaySmall = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 20,
    fontWeight: FontWeight.w500,
    color: AppColors.textPrimary,
    height: 1.3,
  );

  // --- Body ---

  /// Primary body text
  static const TextStyle bodyLarge = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 16,
    fontWeight: FontWeight.w400,
    color: AppColors.textPrimary,
    height: 1.5,
  );

  /// Secondary body text
  static const TextStyle bodyMedium = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 14,
    fontWeight: FontWeight.w400,
    color: AppColors.textSecondary,
    height: 1.5,
  );

  /// Small captions and labels
  static const TextStyle bodySmall = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 12,
    fontWeight: FontWeight.w400,
    color: AppColors.textTertiary,
    height: 1.4,
  );

  // --- Number styles (monospace) ---

  /// Large balance amount
  static const TextStyle numberLarge = TextStyle(
    fontFamily: 'JetBrainsMono',
    fontSize: 32,
    fontWeight: FontWeight.w700,
    color: AppColors.textPrimary,
    height: 1.2,
    letterSpacing: -0.5,
  );

  /// Transaction amount in list
  static const TextStyle numberMedium = TextStyle(
    fontFamily: 'JetBrainsMono',
    fontSize: 16,
    fontWeight: FontWeight.w700,
    color: AppColors.textPrimary,
    height: 1.3,
  );

  /// Small numbers (percentages, badges)
  static const TextStyle numberSmall = TextStyle(
    fontFamily: 'JetBrainsMono',
    fontSize: 12,
    fontWeight: FontWeight.w400,
    color: AppColors.textSecondary,
    height: 1.3,
  );

  // --- Labels ---

  /// Button text
  static const TextStyle labelLarge = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 16,
    fontWeight: FontWeight.w500,
    color: AppColors.textPrimary,
    height: 1.2,
  );

  /// Tab labels, chip text
  static const TextStyle labelMedium = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 14,
    fontWeight: FontWeight.w500,
    color: AppColors.textSecondary,
    height: 1.2,
  );

  /// Very small labels
  static const TextStyle labelSmall = TextStyle(
    fontFamily: 'DMSans',
    fontSize: 11,
    fontWeight: FontWeight.w500,
    color: AppColors.textTertiary,
    height: 1.2,
    letterSpacing: 0.5,
  );
}
