"""Two follow-up questions, kept apart from the main study: each has its own inputs, outputs, figure and README."""
from followups.norway import model as norway
from followups.us_equity_demand import model as us_equity_demand

MODELS = {"norway": norway, "us_equity_demand": us_equity_demand}
