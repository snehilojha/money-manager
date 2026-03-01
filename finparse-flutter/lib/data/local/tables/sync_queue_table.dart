import 'package:drift/drift.dart';

/// Drift table definition for the offline sync queue.
///
/// Every local mutation (create/update/delete) is enqueued here
/// and processed when connectivity is restored.
class SyncQueue extends Table {
  /// Auto-incrementing primary key.
  IntColumn get id => integer().autoIncrement()();

  /// Entity type: "transaction", "budget", etc.
  TextColumn get entityType => text()();

  /// UUID of the entity being synced.
  TextColumn get entityId => text()();

  /// Operation: "create", "update", "delete".
  TextColumn get operation => text()();

  /// JSON payload of the mutation.
  TextColumn get payload => text()();

  /// When the mutation was queued.
  DateTimeColumn get createdAt => dateTime().withDefault(currentDateAndTime)();

  /// Number of sync attempts so far.
  IntColumn get attempts => integer().withDefault(const Constant(0))();

  /// Last error message if sync failed.
  TextColumn get lastError => text().nullable()();
}
