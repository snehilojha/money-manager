import 'package:flutter/material.dart';

/// FinParse color palette — "Refined Dark Minimalism"
///
/// Every color is intentional. The teal accent is THE single brand color.
abstract final class AppColors {
  // --- Surfaces ---

  /// Near-black background, not pure black
  static const Color background = Color(0xFF0A0A0B);

  /// Card/panel background
  static const Color surface = Color(0xFF141415);

  /// Elevated surface (modal, bottom sheet)
  static const Color surfaceVariant = Color(0xFF1C1C1E);

  /// Subtle dividers and borders
  static const Color border = Color(0xFF2A2A2D);

  // --- Text ---

  /// Main text color
  static const Color textPrimary = Color(0xFFF2F2F2);

  /// Muted secondary text
  static const Color textSecondary = Color(0xFF8E8E93);

  /// Very muted tertiary text
  static const Color textTertiary = Color(0xFF48484A);

  // --- Accent ---

  /// Electric teal — THE single brand color
  static const Color accent = Color(0xFF00D4AA);

  /// Accent at 10% opacity for tinted backgrounds
  static const Color accentMuted = Color(0x1A00D4AA);

  // --- Semantic ---

  /// Income / credit — iOS-style green
  static const Color credit = Color(0xFF34C759);

  /// Expense / debit — iOS-style red
  static const Color debit = Color(0xFFFF453A);

  /// Warning — amber
  static const Color warning = Color(0xFFFF9F0A);

  // --- Helpers ---

  /// Transparent
  static const Color transparent = Colors.transparent;

  /// White for overlays
  static const Color white = Color(0xFFFFFFFF);

  /// Pure black for contrast calculations
  static const Color black = Color(0xFF000000);
}
