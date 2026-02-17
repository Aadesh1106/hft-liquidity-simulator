"""
Matching Engine
Handles order execution with realistic timing and fills
"""

from typing import List, Optional, Tuple
from models.order_book import LimitOrderBook, Side, OrderType, Trade
from engine.latency import LatencyModel, SlippageModel, TransactionCostModel


class MatchingEngine:
    """
    Order matching engine with latency and cost modeling
    
    Features:
    - Realistic latency simulation
    - Slippage modeling
    - Transaction cost calculation
    - Order acknowledgment delays
    """
    
    def __init__(
        self,
        order_book: LimitOrderBook,
        latency_model: LatencyModel,
        slippage_model: SlippageModel,
        cost_model: TransactionCostModel
    ):
        """
        Initialize matching engine
        
        Args:
            order_book: Limit order book
            latency_model: Latency model
            slippage_model: Slippage model
            cost_model: Transaction cost model
        """
        self.lob = order_book
        self.latency = latency_model
        self.slippage = slippage_model
        self.costs = cost_model
        
        # Pending orders (order_id -> submission_time)
        self.pending_orders = {}
        
        # Pending cancellations
        self.pending_cancels = {}
    
    def submit_limit_order(
        self,
        side: Side,
        price: float,
        quantity: int,
        timestamp: float
    ) -> Tuple[int, float]:
        """
        Submit limit order with latency
        
        Args:
            side: Order side
            price: Limit price
            quantity: Order quantity
            timestamp: Submission timestamp
            
        Returns:
            (order_id, acknowledgment_time)
        """
        # Add latency
        latency = self.latency.get_latency()
        execution_time = timestamp + latency
        
        # Submit to order book
        order_id, trades = self.lob.submit_limit_order(
            side, price, quantity, execution_time
        )
        
        # Track pending order
        self.pending_orders[order_id] = execution_time
        
        # Acknowledgment time (round trip)
        ack_time = execution_time + self.latency.get_latency()
        
        return order_id, ack_time
    
    def submit_market_order(
        self,
        side: Side,
        quantity: int,
        timestamp: float,
        volatility: float
    ) -> Tuple[int, List[Trade], float, float]:
        """
        Submit market order with slippage
        
        Args:
            side: Order side
            quantity: Order quantity
            timestamp: Submission timestamp
            volatility: Current volatility
            
        Returns:
            (order_id, trades, total_cost, acknowledgment_time)
        """
        # Add latency
        latency = self.latency.get_latency()
        execution_time = timestamp + latency
        
        # Get current spread
        spread = self.lob.get_spread() or 0.01
        
        # Submit to order book
        order_id, trades = self.lob.submit_market_order(
            side, quantity, execution_time
        )
        
        # Calculate slippage and costs
        total_cost = 0.0
        
        for trade in trades:
            # Slippage
            slippage = self.slippage.compute_slippage(
                trade.price,
                trade.quantity,
                volatility,
                spread
            )
            
            # Adjust execution price
            adjusted_price = self.slippage.apply_slippage(
                trade.price,
                side == Side.BID,
                slippage
            )
            
            # Transaction cost (taker)
            notional = adjusted_price * trade.quantity
            tx_cost = self.costs.compute_cost(notional, is_maker=False)
            
            total_cost += tx_cost
        
        # Acknowledgment time
        ack_time = execution_time + self.latency.get_latency()
        
        return order_id, trades, total_cost, ack_time
    
    def cancel_order(
        self,
        order_id: int,
        timestamp: float
    ) -> Tuple[bool, float]:
        """
        Cancel order with latency
        
        Args:
            order_id: Order to cancel
            timestamp: Cancellation request time
            
        Returns:
            (success, acknowledgment_time)
        """
        # Add latency
        latency = self.latency.get_latency()
        execution_time = timestamp + latency
        
        # Cancel in order book
        success = self.lob.cancel_order(order_id)
        
        # Track pending cancellation
        if success:
            self.pending_cancels[order_id] = execution_time
            if order_id in self.pending_orders:
                del self.pending_orders[order_id]
        
        # Acknowledgment time
        ack_time = execution_time + self.latency.get_latency()
        
        return success, ack_time
    
    def get_fill_cost(
        self,
        trade: Trade,
        is_maker: bool
    ) -> float:
        """
        Calculate cost for a fill
        
        Args:
            trade: Executed trade
            is_maker: True if maker (passive fill)
            
        Returns:
            Transaction cost
        """
        notional = trade.price * trade.quantity
        return self.costs.compute_cost(notional, is_maker)
    
    def is_order_pending(self, order_id: int) -> bool:
        """Check if order is still pending acknowledgment"""
        return order_id in self.pending_orders
    
    def acknowledge_order(self, order_id: int) -> None:
        """Mark order as acknowledged"""
        if order_id in self.pending_orders:
            del self.pending_orders[order_id]
