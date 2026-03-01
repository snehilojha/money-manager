/// Indian currency formatting utilities.
///
/// Formats amounts in Indian numbering system: ₹1,23,456.78
class CurrencyFormatter {
  /// Format a number as Indian Rupee string.
  ///
  /// Examples:
  /// - 1234.56 → "₹1,234.56"
  /// - 123456.78 → "₹1,23,456.78"
  /// - 1000000 → "₹10,00,000.00"
  static String formatINR(double amount, {bool showSign = false}) {
    final isNegative = amount < 0;
    final absAmount = amount.abs();
    final parts = absAmount.toStringAsFixed(2).split('.');
    final intPart = parts[0];
    final decPart = parts[1];

    // Apply Indian grouping: last 3 digits, then groups of 2
    final formatted = _indianGrouping(intPart);

    final sign = showSign
        ? (isNegative ? '-' : '+')
        : (isNegative ? '-' : '');

    return '$sign₹$formatted.$decPart';
  }

  /// Format with compact notation for large amounts.
  ///
  /// Examples:
  /// - 1500 → "₹1.5K"
  /// - 150000 → "₹1.5L"
  /// - 15000000 → "₹1.5Cr"
  static String formatCompact(double amount) {
    final abs = amount.abs();
    final sign = amount < 0 ? '-' : '';

    if (abs >= 10000000) {
      return '$sign₹${(abs / 10000000).toStringAsFixed(1)}Cr';
    } else if (abs >= 100000) {
      return '$sign₹${(abs / 100000).toStringAsFixed(1)}L';
    } else if (abs >= 1000) {
      return '$sign₹${(abs / 1000).toStringAsFixed(1)}K';
    }
    return formatINR(amount);
  }

  static String _indianGrouping(String intPart) {
    if (intPart.length <= 3) return intPart;

    final lastThree = intPart.substring(intPart.length - 3);
    var remaining = intPart.substring(0, intPart.length - 3);

    final groups = <String>[];
    while (remaining.length > 2) {
      groups.insert(0, remaining.substring(remaining.length - 2));
      remaining = remaining.substring(0, remaining.length - 2);
    }
    if (remaining.isNotEmpty) {
      groups.insert(0, remaining);
    }

    return '${groups.join(",")},$lastThree';
  }
}
