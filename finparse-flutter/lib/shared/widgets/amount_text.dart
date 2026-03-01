import 'package:flutter/material.dart';

import '../../core/theme/app_colors.dart';
import '../../core/theme/app_typography.dart';
import '../../core/utils/currency_formatter.dart';

/// Monospace amount display widget.
///
/// Renders amounts in JetBrains Mono with color coding:
/// - Green for credit/income
/// - Red for debit/expense
/// - Default for neutral amounts
class AmountText extends StatelessWidget {
  /// Create an amount text widget.
  const AmountText({
    super.key,
    required this.amount,
    this.type,
    this.style,
    this.compact = false,
    this.showSign = false,
  });

  /// The monetary amount to display.
  final double amount;

  /// Transaction type for color coding ("credit", "debit", or null).
  final String? type;

  /// Override text style (defaults to numberMedium).
  final TextStyle? style;

  /// Use compact notation (K, L, Cr).
  final bool compact;

  /// Show +/- sign prefix.
  final bool showSign;

  @override
  Widget build(BuildContext context) {
    final baseStyle = style ?? AppTypography.numberMedium;
    final color = _colorForType(type);
    final formatted = compact
        ? CurrencyFormatter.formatCompact(amount)
        : CurrencyFormatter.formatINR(amount, showSign: showSign);

    return Text(
      formatted,
      style: baseStyle.copyWith(color: color),
    );
  }

  Color _colorForType(String? type) {
    return switch (type) {
      'credit' || 'reversal' => AppColors.credit,
      'debit' || 'transfer' => AppColors.debit,
      _ => AppColors.textPrimary,
    };
  }
}
