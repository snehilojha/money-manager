import 'package:drift/drift.dart';

/// Drift table for locally cached transactions.
class LocalTransactions extends Table {
  /// UUID primary key (matches server ID).
  TextColumn get id => text()();

  /// Transaction type: credit, debit, reversal, transfer.
  TextColumn get type => text()();

  /// Amount as text (Drift doesn't have native Decimal).
  TextColumn get amount => text()();

  /// Currency code.
  TextColumn get currency => text().withDefault(const Constant('INR'))();

  /// Merchant name.
  TextColumn get merchant => text().nullable()();

  /// Category UUID.
  TextColumn get categoryId => text().nullable()();

  /// Balance after transaction.
  TextColumn get balanceAfter => text().nullable()();

  /// Bank name.
  TextColumn get bankName => text()();

  /// Transaction reference.
  TextColumn get transactionRef => text().nullable()();

  /// When the transaction occurred.
  DateTimeColumn get timestamp => dateTime()();

  /// Parser confidence score.
  RealColumn get confidenceScore => real().withDefault(const Constant(0.0))();

  /// Whether this needs user review.
  BoolColumn get needsReview =>
      boolean().withDefault(const Constant(false))();

  /// Whether user has verified.
  BoolColumn get userVerified =>
      boolean().withDefault(const Constant(false))();

  /// When cached locally.
  DateTimeColumn get cachedAt => dateTime().withDefault(currentDateAndTime)();

  @override
  Set<Column> get primaryKey => {id};
}
