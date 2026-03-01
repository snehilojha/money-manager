/// Spacing scale constants for consistent layout.
///
/// Uses a 4px base with deliberate steps: 4, 8, 12, 16, 24, 32, 48, 64.
abstract final class AppSpacing {
  /// 4px — minimal padding, icon gaps
  static const double xs = 4;

  /// 8px — tight padding, list item internal
  static const double sm = 8;

  /// 12px — medium-tight padding
  static const double md = 12;

  /// 16px — standard content padding
  static const double lg = 16;

  /// 24px — section spacing
  static const double xl = 24;

  /// 32px — large section gaps
  static const double xxl = 32;

  /// 48px — page-level spacing
  static const double xxxl = 48;

  /// 64px — hero spacing
  static const double huge = 64;

  // --- Border Radius ---

  /// 8px — small elements (chips, badges)
  static const double radiusSmall = 8;

  /// 16px — medium elements (inputs, buttons)
  static const double radiusMedium = 16;

  /// 20px — cards
  static const double radiusCard = 20;

  /// 24px — large elements (bottom sheets)
  static const double radiusLarge = 24;
}
