import 'package:intl/intl.dart';

/// Date formatting utilities for FinParse UI.
class DateFormatter {
  /// Format as "Today", "Yesterday", or "Mon, 15 Jan"
  static String relative(DateTime date) {
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final dateOnly = DateTime(date.year, date.month, date.day);

    final diff = today.difference(dateOnly).inDays;

    if (diff == 0) return 'Today';
    if (diff == 1) return 'Yesterday';
    if (diff < 7) return DateFormat('EEEE').format(date);
    return DateFormat('EEE, d MMM').format(date);
  }

  /// Format as "15 Jan 2025"
  static String medium(DateTime date) {
    return DateFormat('d MMM yyyy').format(date);
  }

  /// Format as "15 Jan 2025, 2:30 PM"
  static String full(DateTime date) {
    return DateFormat('d MMM yyyy, h:mm a').format(date);
  }

  /// Format as "Jan 2025"
  static String monthYear(DateTime date) {
    return DateFormat('MMM yyyy').format(date);
  }

  /// Format time only: "2:30 PM"
  static String time(DateTime date) {
    return DateFormat('h:mm a').format(date);
  }
}
