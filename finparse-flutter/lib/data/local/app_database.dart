import 'package:drift/drift.dart';

import 'tables/budgets_table.dart';
import 'tables/sync_queue_table.dart';
import 'tables/transactions_table.dart';

// TODO: Run `dart run build_runner build` to generate this file
// part 'app_database.g.dart';

/// Drift local database for offline-first storage.
///
/// Contains cached transactions, budgets, and the sync queue.
///
/// To generate the database implementation:
/// ```bash
/// dart run build_runner build
/// ```
/// Then uncomment the `part` directive above and extend `_$AppDatabase`.
@DriftDatabase(tables: [LocalTransactions, LocalBudgets, SyncQueue])
class AppDatabase {
  /// Schema version for migrations.
  int get schemaVersion => 1;
}
