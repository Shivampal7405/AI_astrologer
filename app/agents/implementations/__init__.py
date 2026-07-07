"""
app/agents/implementations/__init__.py
Auto-imports every concrete agent so the registry can discover them.
"""
from .pandit_ramesh   import PanditRameshAgent
from .dr_priya        import DrPriyaAgent
from .guruji_aditya   import GurujiAdityaAgent
from .sunita_mishra   import SunitaMishraAgent
from .yuvraj_singh    import YuvrajSinghAgent

__all__ = [
    "PanditRameshAgent",
    "DrPriyaAgent",
    "GurujiAdityaAgent",
    "SunitaMishraAgent",
    "YuvrajSinghAgent",
]
