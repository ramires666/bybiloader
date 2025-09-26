import unittest
from unittest.mock import patch, MagicMock
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from datetime import datetime

from app.storage import database
from app.storage.models import Base, RawTradeData, AggregatedMinuteData
import config.config as config

class TestDatabase(unittest.TestCase):

    def setUp(self):
        # Reset global variables before each test
        database._engine = None
        database._session_factory = None

    @patch('app.storage.database.create_engine')
    @patch('app.storage.database.sessionmaker')
    @patch('config.config.DATABASE_URL', "sqlite:///:memory:")
    def test_initialize_database_success(self, mock_sessionmaker, mock_create_engine):
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        mock_session_factory = MagicMock()
        mock_sessionmaker.return_value = mock_session_factory

        database.initialize_database()

        mock_create_engine.assert_called_once_with("sqlite:///:memory:",
                                            pool_size=config.DB_POOL_SIZE,
                                            max_overflow=config.DB_MAX_OVERFLOW,
                                            pool_pre_ping=True,
                                            echo=config.DB_ECHO_SQL)
        mock_sessionmaker.assert_called_once_with(bind=mock_engine)
        self.assertEqual(database._engine, mock_engine)
        self.assertEqual(database._session_factory, mock_session_factory)

    @patch('app.storage.database.create_engine', side_effect=SQLAlchemyError("DB error"))
    @patch('config.config.DATABASE_URL', "sqlite:///:memory:")
    def test_initialize_database_failure(self, mock_create_engine):
        with self.assertRaises(SQLAlchemyError):
            database.initialize_database()
        mock_create_engine.assert_called_once()

    @patch('app.storage.database.initialize_database')
    def test_get_engine(self, mock_initialize_database):
        mock_engine = MagicMock()
        database._engine = mock_engine
        engine = database.get_engine()
        self.assertEqual(engine, mock_engine)
        mock_initialize_database.assert_not_called()

    @patch('app.storage.database.initialize_database')
    def test_get_engine_uninitialized(self, mock_initialize_database):
        database._engine = None # Ensure it's uninitialized
        mock_initialize_database.return_value = None # Simulate initialization
        engine = database.get_engine()
        mock_initialize_database.assert_called_once()

    @patch('app.storage.database.initialize_database')
    def test_get_session_factory(self, mock_initialize_database):
        mock_session_factory = MagicMock()
        database._session_factory = mock_session_factory
        session_factory = database.get_session_factory()
        self.assertEqual(session_factory, mock_session_factory)
        mock_initialize_database.assert_not_called()

    @patch('app.storage.database.initialize_database')
    def test_get_session_factory_uninitialized(self, mock_initialize_database):
        database._session_factory = None # Ensure it's uninitialized
        mock_initialize_database.return_value = None # Simulate initialization
        session_factory = database.get_session_factory()
        mock_initialize_database.assert_called_once()

    @patch('app.storage.database._session_factory')
    def test_get_db_session_success(self, mock_session_factory):
        mock_session = MagicMock(spec=Session)
        mock_session_factory.return_value = mock_session

        with database.get_db_session() as session:
            self.assertEqual(session, mock_session)
        mock_session.commit.assert_called_once()
        mock_session.close.assert_called_once()

    @patch('app.storage.database._session_factory')
    def test_get_db_session_rollback_on_exception(self, mock_session_factory):
        mock_session = MagicMock(spec=Session)
        mock_session_factory.return_value = mock_session

        with self.assertRaises(Exception):
            with database.get_db_session() as session:
                self.assertEqual(session, mock_session)
                raise Exception("Test exception for rollback")
        mock_session.rollback.assert_called_once()
        mock_session.close.assert_called_once()

    @patch('app.storage.database.get_engine')
    def test_create_tables_success(self, mock_get_engine):
        mock_engine = MagicMock()
        mock_get_engine.return_value = mock_engine
        with patch.object(Base.metadata, 'create_all') as mock_create_all:
            database.create_tables()
            mock_create_all.assert_called_once_with(bind=mock_engine)

    @patch('app.storage.database.get_engine', side_effect=SQLAlchemyError("Engine error"))
    def test_create_tables_failure(self, mock_get_engine):
        with self.assertRaises(SQLAlchemyError):
            database.create_tables()

    @patch('app.storage.database.get_db_session')
    def test_store_raw_trade_data_success(self, mock_get_db_session):
        mock_session = MagicMock(spec=Session)
        mock_get_db_session.return_value.__enter__.return_value = mock_session
        trade_data = [
            {
                'timestamp': datetime(2023, 1, 1, 10, 0, 0),
                'symbol': 'BTCUSDT',
                'side': 'Buy',
                'size': 1.0,
                'price': 100.0,
                'tickDirection': 'PlusTick',
                'grossValue': 100.0,
                'homeNotional': 1.0,
                'foreignNotional': 100.0
            }
        ]
        result = database.store_raw_trade_data(trade_data)
        self.assertTrue(result)
        mock_session.bulk_save_objects.assert_called_once()

    @patch('app.storage.database.get_db_session')
    def test_store_raw_trade_data_failure(self, mock_get_db_session):
        mock_session = MagicMock(spec=Session)
        mock_session.bulk_save_objects.side_effect = SQLAlchemyError("Insert error")
        mock_get_db_session.return_value.__enter__.return_value = mock_session
        trade_data = [
            {
                'timestamp': datetime(2023, 1, 1, 10, 0, 0),
                'symbol': 'BTCUSDT',
                'side': 'Buy',
                'size': 1.0,
                'price': 100.0,
                'tickDirection': 'PlusTick',
                'grossValue': 100.0,
                'homeNotional': 1.0,
                'foreignNotional': 100.0
            }
        ]
        result = database.store_raw_trade_data(trade_data)
        self.assertFalse(result)

    @patch('app.storage.database.get_db_session')
    def test_store_aggregated_minute_data_success(self, mock_get_db_session):
        mock_session = MagicMock(spec=Session)
        mock_get_db_session.return_value.__enter__.return_value = mock_session
        aggregated_data = [
            {
                'timestamp': datetime(2023, 1, 1, 10, 0, 0),
                'symbol': 'BTCUSDT',
                'buy_volume': 10.0,
                'sell_volume': 5.0,
                'net_volume': 5.0,
                'open_price': 99.0,
                'high_price': 101.0,
                'low_price': 98.0,
                'close_price': 100.0
            }
        ]
        result = database.store_aggregated_minute_data(aggregated_data)
        self.assertTrue(result)
        mock_session.bulk_save_objects.assert_called_once()

    @patch('app.storage.database.get_db_session')
    def test_get_raw_trade_data_success(self, mock_get_db_session):
        mock_session = MagicMock(spec=Session)
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_order_by_result = MagicMock()
        mock_trade_data = MagicMock(spec=RawTradeData)
        mock_trade_data.timestamp = datetime(2023, 1, 1)
        mock_trade_data.symbol = 'BTCUSDT'
        mock_trade_data.side = 'Buy'
        mock_trade_data.size = 1
        mock_trade_data.price = 100
        mock_trade_data.tick_direction = 'PlusTick'
        mock_trade_data.gross_value = 100
        mock_trade_data.home_notional = 1
        mock_trade_data.foreign_notional = 100
        mock_order_by_result.all.return_value = [mock_trade_data]

        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.order_by.return_value = mock_order_by_result
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        result = database.get_raw_trade_data("BTCUSDT", datetime(2023,1,1), datetime(2023,1,2))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['symbol'], 'BTCUSDT')

    @patch('app.storage.database.get_db_session')
    def test_get_aggregated_minute_data_success(self, mock_get_db_session):
        mock_session = MagicMock(spec=Session)
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_order_by_result = MagicMock()
        mock_aggregated_data = MagicMock(spec=AggregatedMinuteData)
        mock_aggregated_data.timestamp = datetime(2023, 1, 1)
        mock_aggregated_data.symbol = 'BTCUSDT'
        mock_aggregated_data.buy_volume = 10
        mock_aggregated_data.sell_volume = 5
        mock_aggregated_data.net_volume = 5
        mock_aggregated_data.open_price = 100
        mock_aggregated_data.high_price = 101
        mock_aggregated_data.low_price = 99
        mock_aggregated_data.close_price = 100
        mock_order_by_result.all.return_value = [mock_aggregated_data]

        mock_session.query.return_value = mock_query
        mock_query.filter.return_value = mock_filter
        mock_filter.order_by.return_value = mock_order_by_result
        mock_get_db_session.return_value.__enter__.return_value = mock_session

        result = database.get_aggregated_minute_data("BTCUSDT", datetime(2023,1,1), datetime(2023,1,2))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['symbol'], 'BTCUSDT')

if __name__ == '__main__':
    unittest.main()