"""
Limit Order Book (LOB) Implementation
Maintains bid/ask levels with queue position tracking
"""

from collections import defaultdict, deque
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple
import numpy as np


class Side(Enum):
    """Order side"""
    BID = "BID"
    ASK = "ASK"


class OrderType(Enum):
    """Order type"""
    LIMIT = "LIMIT"
    MARKET = "MARKET"


@dataclass
class Order:
    """Order representation"""
    order_id: int
    side: Side
    order_type: OrderType
    price: float
    quantity: int
    timestamp: float
    
    def __hash__(self):
        return hash(self.order_id)


@dataclass
class Trade:
    """Executed trade"""
    timestamp: float
    price: float
    quantity: int
    aggressor_side: Side
    passive_order_id: int
    aggressive_order_id: int


class PriceLevel:
    """Single price level in the order book"""
    
    def __init__(self, price: float):
        self.price = price
        self.orders: deque[Order] = deque()  # FIFO queue
        self.total_quantity = 0
    
    def add_order(self, order: Order) -> None:
        """Add order to this level"""
        self.orders.append(order)
        self.total_quantity += order.quantity
    
    def remove_order(self, order_id: int) -> Optional[Order]:
        """Remove order by ID"""
        for i, order in enumerate(self.orders):
            if order.order_id == order_id:
                removed = self.orders[i]
                del self.orders[i]
                self.total_quantity -= removed.quantity
                return removed
        return None
    
    def match(self, quantity: int) -> List[Tuple[Order, int]]:
        """
        Match incoming quantity against this level
        Returns list of (order, matched_quantity) tuples
        """
        matches = []
        remaining = quantity
        
        while remaining > 0 and self.orders:
            order = self.orders[0]
            matched_qty = min(remaining, order.quantity)
            
            matches.append((order, matched_qty))
            remaining -= matched_qty
            order.quantity -= matched_qty
            self.total_quantity -= matched_qty
            
            if order.quantity == 0:
                self.orders.popleft()
        
        return matches
    
    def is_empty(self) -> bool:
        """Check if level is empty"""
        return len(self.orders) == 0


class LimitOrderBook:
    """
    Full Limit Order Book with matching engine
    
    Features:
    - Multiple price levels (configurable depth)
    - FIFO matching within price levels
    - Price-time priority
    - Queue position tracking
    """
    
    def __init__(self, tick_size: float = 0.01, num_levels: int = 5):
        self.tick_size = tick_size
        self.num_levels = num_levels
        
        # Price levels: {price: PriceLevel}
        self.bids: Dict[float, PriceLevel] = {}
        self.asks: Dict[float, PriceLevel] = {}
        
        # Order tracking
        self.orders: Dict[int, Order] = {}
        self.next_order_id = 1
        
        # Trade history
        self.trades: List[Trade] = []
        
        # Statistics
        self.total_volume = 0
    
    def submit_limit_order(
        self,
        side: Side,
        price: float,
        quantity: int,
        timestamp: float
    ) -> Tuple[int, List[Trade]]:
        """
        Submit limit order
        
        Returns:
            (order_id, list of trades if any)
        """
        # Round price to tick size
        price = self._round_price(price)
        
        order_id = self.next_order_id
        self.next_order_id += 1
        
        order = Order(
            order_id=order_id,
            side=side,
            order_type=OrderType.LIMIT,
            price=price,
            quantity=quantity,
            timestamp=timestamp
        )
        
        trades = []
        
        # Check for immediate matching
        if side == Side.BID:
            # Buy order: match against asks
            trades = self._match_order(order, self.asks, timestamp, ascending=True)
        else:
            # Sell order: match against bids
            trades = self._match_order(order, self.bids, timestamp, ascending=False)
        
        # Add remaining quantity to book
        if order.quantity > 0:
            self.orders[order_id] = order
            book = self.bids if side == Side.BID else self.asks
            
            if price not in book:
                book[price] = PriceLevel(price)
            book[price].add_order(order)
        
        return order_id, trades
    
    def submit_market_order(
        self,
        side: Side,
        quantity: int,
        timestamp: float
    ) -> Tuple[int, List[Trade]]:
        """
        Submit market order (immediate execution)
        
        Returns:
            (order_id, list of trades)
        """
        order_id = self.next_order_id
        self.next_order_id += 1
        
        # Market order has no price limit
        order = Order(
            order_id=order_id,
            side=side,
            order_type=OrderType.MARKET,
            price=float('inf') if side == Side.BID else 0.0,
            quantity=quantity,
            timestamp=timestamp
        )
        
        if side == Side.BID:
            trades = self._match_order(order, self.asks, timestamp, ascending=True)
        else:
            trades = self._match_order(order, self.bids, timestamp, ascending=False)
        
        return order_id, trades
    
    def cancel_order(self, order_id: int) -> bool:
        """Cancel an order"""
        if order_id not in self.orders:
            return False
        
        order = self.orders[order_id]
        book = self.bids if order.side == Side.BID else self.asks
        
        if order.price in book:
            removed = book[order.price].remove_order(order_id)
            if removed and book[order.price].is_empty():
                del book[order.price]
        
        del self.orders[order_id]
        return True
    
    def get_best_bid(self) -> Optional[float]:
        """Get best bid price"""
        if not self.bids:
            return None
        return max(self.bids.keys())
    
    def get_best_ask(self) -> Optional[float]:
        """Get best ask price"""
        if not self.asks:
            return None
        return min(self.asks.keys())
    
    def get_mid_price(self) -> Optional[float]:
        """Get mid price"""
        best_bid = self.get_best_bid()
        best_ask = self.get_best_ask()
        
        if best_bid is None or best_ask is None:
            return None
        
        return (best_bid + best_ask) / 2.0
    
    def get_spread(self) -> Optional[float]:
        """Get bid-ask spread"""
        best_bid = self.get_best_bid()
        best_ask = self.get_best_ask()
        
        if best_bid is None or best_ask is None:
            return None
        
        return best_ask - best_bid
    
    def get_depth(self, side: Side, num_levels: Optional[int] = None) -> List[Tuple[float, int]]:
        """
        Get order book depth
        
        Returns:
            List of (price, total_quantity) tuples
        """
        if num_levels is None:
            num_levels = self.num_levels
        
        book = self.bids if side == Side.BID else self.asks
        
        if not book:
            return []
        
        # Sort prices
        prices = sorted(book.keys(), reverse=(side == Side.BID))[:num_levels]
        
        return [(price, book[price].total_quantity) for price in prices]
    
    def get_queue_position(self, order_id: int) -> Optional[int]:
        """Get position in queue for an order"""
        if order_id not in self.orders:
            return None
        
        order = self.orders[order_id]
        book = self.bids if order.side == Side.BID else self.asks
        
        if order.price not in book:
            return None
        
        level = book[order.price]
        for i, o in enumerate(level.orders):
            if o.order_id == order_id:
                return i
        
        return None
    
    def _match_order(
        self,
        order: Order,
        book: Dict[float, PriceLevel],
        timestamp: float,
        ascending: bool
    ) -> List[Trade]:
        """Match order against book"""
        trades = []
        
        if not book:
            return trades
        
        # Get sorted prices
        prices = sorted(book.keys(), reverse=not ascending)
        
        for price in prices:
            # Check price limit
            if order.side == Side.BID and price > order.price:
                break
            if order.side == Side.ASK and price < order.price:
                break
            
            level = book[price]
            matches = level.match(order.quantity)
            
            for matched_order, matched_qty in matches:
                trade = Trade(
                    timestamp=timestamp,
                    price=price,
                    quantity=matched_qty,
                    aggressor_side=order.side,
                    passive_order_id=matched_order.order_id,
                    aggressive_order_id=order.order_id
                )
                trades.append(trade)
                self.total_volume += matched_qty
                
                # Remove fully filled passive order
                if matched_order.quantity == 0:
                    if matched_order.order_id in self.orders:
                        del self.orders[matched_order.order_id]
            
            order.quantity -= sum(qty for _, qty in matches)
            
            # Clean up empty level
            if level.is_empty():
                del book[price]
            
            if order.quantity == 0:
                break
        
        self.trades.extend(trades)
        return trades
    
    def _round_price(self, price: float) -> float:
        """Round price to tick size"""
        return round(price / self.tick_size) * self.tick_size
    
    def get_book_state(self) -> Dict:
        """Get current book state for analysis"""
        return {
            'best_bid': self.get_best_bid(),
            'best_ask': self.get_best_ask(),
            'mid_price': self.get_mid_price(),
            'spread': self.get_spread(),
            'bid_depth': self.get_depth(Side.BID),
            'ask_depth': self.get_depth(Side.ASK),
            'num_orders': len(self.orders),
            'total_volume': self.total_volume
        }
