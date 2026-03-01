import 'package:drift/drift.dart';

/// Drift table for locally cached budgets.
class LocalBudgets extends Table {
  /// UUID primary key (matches server ID).
  TextColumn get id => text()();

  /// Category UUID.
  TextColumn get categoryId => text()();

  /// Budget amount as text.
  TextColumn get amount => text()();

  /// Period: "weekly" or "monthly".
  TextColumn get period => text()();

  /// Alert threshold percentage.
  IntColumn get alertAtPercent =>
      integer().withDefault(const Constant(80))();

  /// Whether budget is active.
  BoolColumn get isActive =>
      boolean().withDefault(const Constant(true))();

  /// When cached locally.
  DateTimeColumn get cachedAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}
