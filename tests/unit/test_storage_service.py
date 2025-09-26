import unittest
from unittest.mock import patch, MagicMock, call
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime, timedelta

from app.storage.service import DatabaseService
from app.storage.models import RawTradeData, AggregatedMinuteData, Base

class TestDatabaseService(unittest.TestCase):

    def setUp(self):
        self.service = DatabaseService()

    @patch('app.storage.service.get_engine')
    @patch('app.storage.service.DatabaseService.create_tables')
    def test_initialize_success(self, mock_create_tables, mock_get_engine):
        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine
        self.service._engine = None # Ensure it's uninitialized

        result = self.service.initialize()

        self.assertTrue(result)
        self.assertTrue(self.service._initialized)
        self.assertEqual(self.service._engine, mock_engine)
        mock_create_tables.assert_called_once()

    @patch('app.storage.service.get_engine', side_effect=Exception("Engine error"))
    def test_initialize_failure(self, mock_get_engine):
        result = self.service.initialize()
        self.assertFalse(result)
        self.assertFalse(self.service._initialized)

    @patch.object(Base.metadata, 'create_all')
    def test_create_tables_success(self, mock_create_all):
        self.service._engine = MagicMock()
        self.service.create_tables()
        mock_create_all.assert_called_once_with(bind=self.service._engine)

    @patch.object(Base.metadata, 'create_all', side_effect=SQLAlchemyError("Table creation error"))
    def test_create_tables_failure(self, mock_create_all):
        self.service._engine = MagicMock()
        with self.assertRaises(SQLAlchemyError):
            self.service.create_tables()

    @patch('app.storage.service.get_db_session')
    @patch('app.storage.service.RawTradeData.from_dict')
    def test_bulk_insert_raw_trades_success(self, mock_from_dict, mock_get_db_session):
        mock_session = MagicMock()
        mock_get_db_session.return_value.__enter__.return_value = mock_session
        trade_data = [{'symbol': 'BTCUSDT'}]
        mock_from_dict.return_value = MagicMock(spec=RawTradeData)

        result = self.service.bulk_insert_raw_trades(trade_data)

        self.assertTrue(result)
        mock_from_dict.assert_called_once_with(trade_data[0])
        mock_session.bulk_save_objects.assert_called_once()

    @patch('app.storage.service.get_db_session')
    def test_bulk_insert_raw_trades_empty_data(self, mock_get_db_session):
        result = self.service.bulk_insert_raw_trades([])
        self.assertTrue(result)
        mock_get_db_session.assert_not_called()

    @patch('app.storage.service.get_db_session')
    @patch('app.storage.service.AggregatedMinuteData.from_dict')
    @patch('app.storage.service.DatabaseService._verify_bulk_insert_success', return_value=1)
    def test_bulk_insert_aggregated_data_success(self, mock_verify, mock_from_dict, mock_get_db_session):
        mock_session = MagicMock()
        mock_get_db_session.return_value.__enter__.return_value = mock_session
        aggregated_data = [{'symbol': 'BTCUSDT'}]
        mock_from_dict.return_value = MagicMock(spec=AggregatedMinuteData)

        result = self.service.bulk_insert_aggregated_data(aggregated_data)

        self.assertTrue(result)
        mock_from_dict.assert_called_once_with(aggregated_data[0])
        mock_session.bulk_save_objects.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_verify.assert_called_once_with(len(aggregated_data))

    @patch('app.storage.service.get_db_session')
    def test_bulk_insert_aggregated_data_failure(self, mock_get_db_session):
        mock_session = MagicMock()
        mock_session.bulk_save_objects.side_effect = SQLAlchemyError("Insert error")
        mock_get_db_session.return_value.__enter__.return_value = mock_session
        aggregated_data = [{'symbol': 'BTCUSDT'}]

        result = self.service.bulk_insert_aggregated_data(aggregated_data)

        self.assertFalse(result)

    @patch('app.storage.service.get_db_session')
    def test_get_raw_trades_by_symbol_and_timerange(self, mock_get_db_session):
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_order_by = MagicMock()
        mock_all = MagicMock(return_value=[
            MagicMock(spec=RawTradeData, to_dict=lambda: {'symbol': 'BTCUSDT'})
        ])

        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.order_by.return_value = mock_all
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        start = datetime(2023,1,1)
        end = datetime(2023,1,2)
        result = self.service.get_raw_trades_by_symbol_and_timerange("BTCUSDT", start, end)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['symbol'], 'BTCUSDT')
        mock_query.filter.assert_called_once()
        mock_all.all.assert_called_once()

    @patch('app.storage.service.get_db_session')
    def test_get_aggregated_data_by_symbol_and_timerange(self, mock_get_db_session):
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_order_by = MagicMock()
        mock_all = MagicMock(return_value=[
            MagicMock(spec=AggregatedMinuteData, to_dict=lambda: {'symbol': 'BTCUSDT'})
        ])

        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.order_by.return_value = mock_all
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        start = datetime(2023,1,1)
        end = datetime(2023,1,2)
        result = self.service.get_aggregated_data_by_symbol_and_timerange("BTCUSDT", start, end)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['symbol'], 'BTCUSDT')
        mock_query.filter.assert_called_once()
        mock_all.all.assert_called_once()

    @patch('app.storage.service.get_db_session')
    def test_get_available_symbols(self, mock_get_db_session):
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_distinct = MagicMock()
        mock_all = MagicMock(return_value=[('BTCUSDT',), ('ETHUSDT',)])

        mock_session.query.return_value = mock_query
        mock_query.distinct.return_value = mock_distinct
        mock_distinct.all.return_value = mock_all
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        result = self.service.get_available_symbols()

        self.assertEqual(result, ['BTCUSDT', 'ETHUSDT'])
        mock_query.distinct.assert_called_once()

    @patch('app.storage.service.get_db_session')
    def test_get_data_statistics(self, mock_get_db_session):
        mock_session = MagicMock()
        mock_scalar = MagicMock(side_effect=[10, 5, 2]) # raw_count, agg_count, symbol_count
        mock_first = MagicMock(side_effect=[
            MagicMock(min_date=datetime(2023,1,1), max_date=datetime(2023,1,2)), # raw dates
            MagicMock(min_date=datetime(2023,1,1), max_date=datetime(2023,1,2))  # agg dates
        ])

        mock_session.query.return_value.filter.return_value.scalar = mock_scalar
        mock_session.query.return_value.scalar = mock_scalar
        mock_session.query.return_value.first = mock_first
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        result = self.service.get_data_statistics()

        self.assertIn('raw_trade_count', result)
        self.assertEqual(result['raw_trade_count'], 10)
        self.assertEqual(result['symbol_count'], 2)

    @patch('app.storage.service.get_db_session')
    def test_check_if_data_exists(self, mock_get_db_session):
        mock_session = MagicMock()
        mock_scalar = MagicMock(return_value=1)
        mock_session.query.return_value.filter.return_value.scalar.return_value = mock_scalar
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        start = datetime(2023,1,1)
        end = datetime(2023,1,2)
        result = self.service.check_if_data_exists("BTCUSDT", start, end, 'raw')
        self.assertTrue(result)

        result = self.service.check_if_data_exists("BTCUSDT", start, end, 'aggregated')
        self.assertTrue(result)

    @patch('app.storage.service.get_db_session')
    def test_delete_old_data(self, mock_get_db_session):
        mock_session = MagicMock()
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_delete = MagicMock(return_value=5) # Number of deleted rows

        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.delete.return_value = mock_delete
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        result = self.service.delete_old_data(days_to_keep=1)

        self.assertTrue(result)
        self.assertEqual(mock_delete.call_count, 2) # Called for RawTradeData and AggregatedMinuteData

    @patch('app.storage.service.get_db_session')
    def test_verify_bulk_insert_success(self, mock_get_db_session):
        mock_session = MagicMock()
        mock_scalar = MagicMock(return_value=10)
        mock_session.query.return_value.scalar.return_value = mock_scalar
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        result = self.service._verify_bulk_insert_success(10)
        self.assertEqual(result, 10)

if __name__ == '__main__':
    unittest.main()