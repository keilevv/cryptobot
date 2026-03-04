class PortfolioManager:
    """Tracks current real-time position and daily PnL."""
    
    def __init__(self):
        self.has_open_position = False
        self.entry_price = 0.0
        self.quantity = 0.0
        self.daily_realized_pnl = 0.0
        
    def open_position(self, price: float, quantity: float):
        """Records a new position."""
        self.has_open_position = True
        self.entry_price = price
        self.quantity = quantity
        
    def close_position(self, exit_price: float) -> float:
        """Closes position and adds to daily realized PnL."""
        if not self.has_open_position:
            return 0.0
            
        pnl = (exit_price - self.entry_price) * self.quantity
        self.daily_realized_pnl += pnl
        
        self.has_open_position = False
        self.entry_price = 0.0
        self.quantity = 0.0
        
        return pnl
