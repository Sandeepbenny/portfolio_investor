# app/analysis/pipeline.py
class StrategyPipeline:
    """Passes historical market data through the selected strategy to generate actionable signals."""
    def __init__(self):
        self.strategy = None
        
    def set_strategy(self, strategy):
        self.strategy = strategy
        
    def run(self, df):
        if self.strategy is None:
            raise ValueError("No strategy set in pipeline")
        return self.strategy.generate_signals(df)