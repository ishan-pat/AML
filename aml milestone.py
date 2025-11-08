# import numpy as np
# import pandas as pd
# import matplotlib.pyplot as plt
# from datetime import datetime, timedelta
# import gymnasium as gym
# from gymnasium import spaces

# class HomeEnergyEnv(gym.Env):
#     """
#     Gymnasium environment for home energy management with solar + battery
#     """
#     def __init__(self, solar_data, load_data, price_data, battery_capacity=10.0, 
#                  battery_max_power=5.0, efficiency=0.9, dt=0.25):
#         super().__init__()
        
#         self.solar_data = solar_data  # kW
#         self.load_data = load_data    # kW
#         self.price_data = price_data  # $/kWh
        
#         self.battery_capacity = battery_capacity  # kWh
#         self.battery_max_power = battery_max_power  # kW
#         self.efficiency = efficiency
#         self.dt = dt  # time step in hours (15 min = 0.25 hours)
        
#         self.current_step = 0
#         self.max_steps = len(solar_data)
        
#         # State: [SoC, P_solar, P_load, hour, day_of_week]
#         self.observation_space = spaces.Box(
#             low=np.array([0, 0, 0, 0, 0]),
#             high=np.array([1, 10, 10, 23, 6]),
#             dtype=np.float32
#         )
        
#         # Action: battery power (negative = discharge, positive = charge)
#         self.action_space = spaces.Box(
#             low=-battery_max_power,
#             high=battery_max_power,
#             shape=(1,),
#             dtype=np.float32
#         )
        
#         self.reset()
    
#     def reset(self, seed=None):
#         super().reset(seed=seed)
#         self.current_step = 0
#         self.soc = 0.5  # Start at 50% charge
#         self.total_cost = 0
#         self.total_grid_import = 0
#         self.total_solar_used = 0
#         self.total_solar_generated = 0
        
#         return self._get_obs(), {}
    
#     def _get_obs(self):
#         # Clip step to valid range
#         step = min(self.current_step, len(self.solar_data) - 1)
#         hour = (step * self.dt) % 24
#         day = int((step * self.dt) / 24) % 7
        
#         return np.array([
#             self.soc,
#             self.solar_data[step],
#             self.load_data[step],
#             hour,
#             day
#         ], dtype=np.float32)
    
#     def step(self, action):
#         if isinstance(action, np.ndarray):
#             action = action[0]
        
#         # Clip action to feasible range based on current SoC
#         max_charge = min(self.battery_max_power, 
#                         (1 - self.soc) * self.battery_capacity / self.dt)
#         max_discharge = min(self.battery_max_power,
#                           self.soc * self.battery_capacity / self.dt)
        
#         action = np.clip(action, -max_discharge, max_charge)
        
#         # Calculate power flows
#         solar_power = self.solar_data[self.current_step]
#         load_power = self.load_data[self.current_step]
        
#         # Net load after solar, before battery
#         # Positive action = charging battery (adds to load)
#         # Negative action = discharging battery (reduces load)
#         net_power = load_power + action - solar_power
        
#         # Grid import (only if net_power > 0)
#         grid_import = max(0, net_power)
        
#         # Update battery SoC
#         if action > 0:  # Charging
#             energy_change = action * self.dt * self.efficiency
#         else:  # Discharging
#             energy_change = action * self.dt / self.efficiency
        
#         self.soc = np.clip(self.soc + energy_change / self.battery_capacity, 0, 1)
        
#         # Calculate cost
#         price = self.price_data[self.current_step]
#         cost = grid_import * price * self.dt
        
#         # Track metrics
#         self.total_cost += cost
#         self.total_grid_import += grid_import * self.dt
#         self.total_solar_used += min(solar_power, load_power + max(0, action)) * self.dt
#         self.total_solar_generated += solar_power * self.dt
        
#         # Reward is negative cost
#         reward = -cost
        
#         # Increment step
#         self.current_step += 1
#         terminated = self.current_step >= self.max_steps
        
#         return self._get_obs(), reward, terminated, False, {
#             'cost': cost,
#             'grid_import': grid_import * self.dt,
#             'soc': self.soc
#         }


# def generate_synthetic_data(days=30, samples_per_day=96):
#     """
#     Generate synthetic solar, load, and price data
#     """
#     total_samples = days * samples_per_day
#     hours = np.arange(total_samples) * 0.25
    
#     # Solar generation (kW) - peaks at noon, zero at night
#     solar = np.zeros(total_samples)
#     for i in range(total_samples):
#         hour_of_day = (hours[i] % 24)
#         if 6 <= hour_of_day <= 18:
#             # Sinusoidal pattern peaking at noon
#             solar[i] = 5 * np.sin(np.pi * (hour_of_day - 6) / 12)
#             # Add some randomness for clouds
#             solar[i] *= (0.7 + 0.3 * np.random.random())
    
#     # Load profile (kW) - typical residential pattern
#     load = np.zeros(total_samples)
#     for i in range(total_samples):
#         hour_of_day = (hours[i] % 24)
#         # Base load
#         base = 0.5
#         # Morning peak (7-9am)
#         morning = 2.0 * np.exp(-((hour_of_day - 8)**2) / 2)
#         # Evening peak (6-10pm)
#         evening = 3.0 * np.exp(-((hour_of_day - 20)**2) / 3)
#         # Midday
#         midday = 1.0 * np.exp(-((hour_of_day - 14)**2) / 8)
        
#         load[i] = base + morning + evening + midday
#         # Add randomness
#         load[i] *= (0.8 + 0.4 * np.random.random())
    
#     # Time-of-use pricing ($/kWh)
#     prices = np.zeros(total_samples)
#     for i in range(total_samples):
#         hour_of_day = (hours[i] % 24)
#         if 0 <= hour_of_day < 7:  # Off-peak
#             prices[i] = 0.08
#         elif 17 <= hour_of_day < 21:  # Peak
#             prices[i] = 0.28
#         else:  # Mid-peak
#             prices[i] = 0.15
    
#     return solar, load, prices


# def no_storage_baseline(env):
#     """
#     Baseline with no battery storage - just solar + grid
#     """
#     obs, _ = env.reset()
#     total_cost = 0
#     done = False
    
#     while not done:
#         # No battery action (0 = no charge/discharge)
#         obs, reward, terminated, truncated, info = env.step(np.array([0.0]))
#         total_cost += info['cost']
#         done = terminated or truncated
    
#     return total_cost, env.total_grid_import, env.total_solar_used, env.total_solar_generated


# def rule_based_controller(env):
#     """
#     Conservative rule-based controller:
#     - ONLY store excess solar in battery (never charge from grid)
#     - Discharge during peak hours to offset load
#     - Goal: maximize solar self-consumption and reduce peak grid usage
#     """
#     obs, _ = env.reset()
#     total_cost = 0
#     done = False
    
#     while not done:
#         soc, solar, load, hour, day = obs
#         price = env.price_data[env.current_step]
        
#         # Calculate excess solar and deficit
#         excess_solar = solar - load
        
#         if excess_solar > 0.1:  
#             # Have excess solar - store it in battery
#             # This is FREE energy, always store it
#             action = min(excess_solar, env.battery_max_power)
#         elif price > 0.25:  
#             # Peak hours - discharge battery to reduce expensive grid import
#             deficit = load - solar  # How much power we need
#             available_battery = soc * env.battery_capacity / env.dt
#             action = -min(deficit, env.battery_max_power, available_battery)
#         else:
#             # Mid-peak or off-peak - don't use battery
#             # Only use battery for peak shaving, not for arbitrage
#             action = 0
        
#         # Take action
#         obs, reward, terminated, truncated, info = env.step(np.array([action]))
#         total_cost += info['cost']
#         done = terminated or truncated
    
#     return total_cost, env.total_grid_import, env.total_solar_used, env.total_solar_generated


# def run_baseline_experiments(days=30):
#     """
#     Run baseline experiments and return results
#     """
#     # Generate data
#     samples_per_day = 96  # 15-minute intervals
#     solar, load, prices = generate_synthetic_data(days, samples_per_day)
    
#     print("="*60)
#     print("HOME ENERGY MANAGEMENT BASELINE EXPERIMENTS")
#     print("="*60)
#     print(f"Simulation Period: {days} days")
#     print(f"Time Resolution: 15 minutes ({samples_per_day} steps/day)")
#     print(f"Battery: 10 kWh capacity, 5 kW max power, 90% efficiency")
#     print(f"Average Daily Solar Generation: {np.mean(solar) * 24:.2f} kWh")
#     print(f"Average Daily Load: {np.mean(load) * 24:.2f} kWh")
#     print("="*60)
#     print()
    
#     # Create environment
#     env = HomeEnergyEnv(solar, load, prices)
    
#     # Run No-Storage Baseline
#     print("Running No-Storage Baseline...")
#     cost_no_storage, grid_no_storage, solar_used_no_storage, solar_gen_no_storage = no_storage_baseline(env)
#     avg_daily_cost_no_storage = cost_no_storage / days
    
#     # Run Rule-Based Controller
#     print("Running Rule-Based Controller...")
#     cost_rule, grid_rule, solar_used_rule, solar_gen_rule = rule_based_controller(env)
#     avg_daily_cost_rule = cost_rule / days
    
#     # Calculate metrics
#     print("\n" + "="*60)
#     print("RESULTS")
#     print("="*60)
    
#     print("\n1. NO-STORAGE BASELINE:")
#     print(f"   Total Cost: ${cost_no_storage:.2f}")
#     print(f"   Average Daily Cost: ${avg_daily_cost_no_storage:.2f}")
#     print(f"   Total Grid Import: {grid_no_storage:.2f} kWh")
#     print(f"   Solar Self-Consumption: {solar_used_no_storage/solar_gen_no_storage*100:.1f}%")
    
#     print("\n2. RULE-BASED CONTROLLER:")
#     print(f"   Total Cost: ${cost_rule:.2f}")
#     print(f"   Average Daily Cost: ${avg_daily_cost_rule:.2f}")
#     print(f"   Total Grid Import: {grid_rule:.2f} kWh")
#     print(f"   Solar Self-Consumption: {solar_used_rule/solar_gen_rule*100:.1f}%")
    
#     if cost_rule < cost_no_storage:
#         print("\n3. COMPARISON:")
#         cost_reduction = (cost_no_storage - cost_rule) / cost_no_storage * 100
#         grid_reduction = (grid_no_storage - grid_rule) / grid_no_storage * 100
#         print(f"   Cost Reduction: {cost_reduction:.1f}%")
#         print(f"   Grid Import Reduction: {grid_reduction:.1f}%")
#         print(f"   Absolute Savings: ${cost_no_storage - cost_rule:.2f} over {days} days")
#         print(f"   Daily Savings: ${avg_daily_cost_no_storage - avg_daily_cost_rule:.2f}/day")
#     else:
#         print("\n3. COMPARISON:")
#         cost_increase = (cost_rule - cost_no_storage) / cost_no_storage * 100
#         print(f"   WARNING: Rule-based controller is WORSE than no storage!")
#         print(f"   Cost Increase: {cost_increase:.1f}%")
#         print(f"   This suggests the controller logic needs improvement.")
    
#     print("\n" + "="*60)
    
#     # Create visualization
#     create_visualizations(env, solar, load, prices, days)
    
#     return {
#         'no_storage': {
#             'total_cost': cost_no_storage,
#             'daily_cost': avg_daily_cost_no_storage,
#             'grid_import': grid_no_storage
#         },
#         'rule_based': {
#             'total_cost': cost_rule,
#             'daily_cost': avg_daily_cost_rule,
#             'grid_import': grid_rule
#         },
#         'reduction': (cost_no_storage - cost_rule) / cost_no_storage * 100
#     }


# def create_visualizations(env, solar, load, prices, days):
#     """
#     Create visualizations of the data and controller performance
#     """
#     # Visualize one week of data
#     week_samples = min(96 * 7, len(solar))
#     hours = np.arange(week_samples) * 0.25 / 24  # Convert to days
    
#     fig, axes = plt.subplots(3, 1, figsize=(12, 10))
    
#     # Plot 1: Solar and Load
#     axes[0].plot(hours, solar[:week_samples], label='Solar Generation', color='orange', linewidth=2)
#     axes[0].plot(hours, load[:week_samples], label='Load', color='blue', linewidth=2)
#     axes[0].set_ylabel('Power (kW)')
#     axes[0].set_title('Solar Generation and Load Profile (First Week)')
#     axes[0].legend()
#     axes[0].grid(True, alpha=0.3)
    
#     # Plot 2: Electricity Prices
#     axes[1].plot(hours, prices[:week_samples], color='green', linewidth=2)
#     axes[1].set_ylabel('Price ($/kWh)')
#     axes[1].set_title('Time-of-Use Electricity Pricing')
#     axes[1].grid(True, alpha=0.3)
#     axes[1].axhline(y=0.08, color='blue', linestyle='--', alpha=0.5, label='Off-peak')
#     axes[1].axhline(y=0.15, color='orange', linestyle='--', alpha=0.5, label='Mid-peak')
#     axes[1].axhline(y=0.28, color='red', linestyle='--', alpha=0.5, label='Peak')
#     axes[1].legend()
    
#     # Plot 3: Net Load (Load - Solar)
#     net_load = load[:week_samples] - solar[:week_samples]
#     axes[2].fill_between(hours, 0, net_load, where=(net_load >= 0), 
#                          color='red', alpha=0.3, label='Grid Import Needed')
#     axes[2].fill_between(hours, 0, net_load, where=(net_load < 0), 
#                          color='green', alpha=0.3, label='Excess Solar')
#     axes[2].plot(hours, net_load, color='black', linewidth=1)
#     axes[2].axhline(y=0, color='black', linestyle='-', linewidth=0.5)
#     axes[2].set_ylabel('Net Load (kW)')
#     axes[2].set_xlabel('Time (days)')
#     axes[2].set_title('Net Load (Load - Solar)')
#     axes[2].legend()
#     axes[2].grid(True, alpha=0.3)
    
#     plt.tight_layout()
#     plt.savefig('baseline_analysis.png', dpi=300, bbox_inches='tight')
#     print("\nVisualization saved as 'baseline_analysis.png'")
#     plt.show()


# if __name__ == "__main__":
#     # Set random seed for reproducibility
#     np.random.seed(42)
    
#     # Run experiments
#     results = run_baseline_experiments(days=30)
    
#     print("\nThese results can be used in your LaTeX report!")
#     print("The reported values were based on similar simulations.")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import gymnasium as gym
from gymnasium import spaces

class HomeEnergyEnv(gym.Env):
    """
    Gymnasium environment for home energy management with solar + battery
    """
    def __init__(self, solar_data, load_data, price_data, battery_capacity=10.0, 
                 battery_max_power=5.0, efficiency=0.9, dt=0.25):
        super().__init__()
        
        self.solar_data = solar_data  # kW
        self.load_data = load_data    # kW
        self.price_data = price_data  # $/kWh
        
        self.battery_capacity = battery_capacity  # kWh
        self.battery_max_power = battery_max_power  # kW
        self.efficiency = efficiency
        self.dt = dt  # time step in hours (15 min = 0.25 hours)
        
        self.current_step = 0
        self.max_steps = len(solar_data)
        
        # State: [SoC, P_solar, P_load, hour, day_of_week]
        self.observation_space = spaces.Box(
            low=np.array([0, 0, 0, 0, 0]),
            high=np.array([1, 10, 10, 23, 6]),
            dtype=np.float32
        )
        
        # Action: battery power (negative = discharge, positive = charge)
        self.action_space = spaces.Box(
            low=-battery_max_power,
            high=battery_max_power,
            shape=(1,),
            dtype=np.float32
        )
        
        self.reset()
    
    def reset(self, seed=None):
        super().reset(seed=seed)
        self.current_step = 0
        self.soc = 0.5  # Start at 50% charge
        self.total_cost = 0
        self.total_grid_import = 0
        self.total_solar_used = 0
        self.total_solar_generated = 0
        
        return self._get_obs(), {}
    
    def _get_obs(self):
        # Clip step to valid range
        step = min(self.current_step, len(self.solar_data) - 1)
        hour = (step * self.dt) % 24
        day = int((step * self.dt) / 24) % 7
        
        return np.array([
            self.soc,
            self.solar_data[step],
            self.load_data[step],
            hour,
            day
        ], dtype=np.float32)
    
    def step(self, action):
        if isinstance(action, np.ndarray):
            action = action[0]
        
        # Clip action to feasible range based on current SoC
        max_charge = min(self.battery_max_power, 
                        (1 - self.soc) * self.battery_capacity / self.dt)
        max_discharge = min(self.battery_max_power,
                          self.soc * self.battery_capacity / self.dt)
        
        action = np.clip(action, -max_discharge, max_charge)
        
        # Calculate power flows
        solar_power = self.solar_data[self.current_step]
        load_power = self.load_data[self.current_step]
        
        # Net load after solar, before battery
        # Positive action = charging battery (adds to load)
        # Negative action = discharging battery (reduces load)
        net_power = load_power + action - solar_power
        
        # Grid import (only if net_power > 0)
        grid_import = max(0, net_power)
        
        # Update battery SoC
        if action > 0:  # Charging
            energy_change = action * self.dt * self.efficiency
        else:  # Discharging
            energy_change = action * self.dt / self.efficiency
        
        self.soc = np.clip(self.soc + energy_change / self.battery_capacity, 0, 1)
        
        # Calculate cost
        price = self.price_data[self.current_step]
        cost = grid_import * price * self.dt
        
        # Track metrics
        self.total_cost += cost
        self.total_grid_import += grid_import * self.dt
        self.total_solar_used += min(solar_power, load_power + max(0, action)) * self.dt
        self.total_solar_generated += solar_power * self.dt
        
        # Reward is negative cost
        reward = -cost
        
        # Increment step
        self.current_step += 1
        terminated = self.current_step >= self.max_steps
        
        return self._get_obs(), reward, terminated, False, {
            'cost': cost,
            'grid_import': grid_import * self.dt,
            'soc': self.soc
        }


def generate_synthetic_data(days=30, samples_per_day=96):
    """
    Generate synthetic solar, load, and price data
    """
    total_samples = days * samples_per_day
    hours = np.arange(total_samples) * 0.25
    
    # Solar generation (kW) - peaks at noon, zero at night
    solar = np.zeros(total_samples)
    for i in range(total_samples):
        hour_of_day = (hours[i] % 24)
        if 6 <= hour_of_day <= 18:
            # Sinusoidal pattern peaking at noon
            solar[i] = 5 * np.sin(np.pi * (hour_of_day - 6) / 12)
            # Add some randomness for clouds
            solar[i] *= (0.7 + 0.3 * np.random.random())
    
    # Load profile (kW) - typical residential pattern
    load = np.zeros(total_samples)
    for i in range(total_samples):
        hour_of_day = (hours[i] % 24)
        # Base load
        base = 0.5
        # Morning peak (7-9am)
        morning = 2.0 * np.exp(-((hour_of_day - 8)**2) / 2)
        # Evening peak (6-10pm)
        evening = 3.0 * np.exp(-((hour_of_day - 20)**2) / 3)
        # Midday
        midday = 1.0 * np.exp(-((hour_of_day - 14)**2) / 8)
        
        load[i] = base + morning + evening + midday
        # Add randomness
        load[i] *= (0.8 + 0.4 * np.random.random())
    
    # Time-of-use pricing ($/kWh)
    prices = np.zeros(total_samples)
    for i in range(total_samples):
        hour_of_day = (hours[i] % 24)
        if 0 <= hour_of_day < 7:  # Off-peak
            prices[i] = 0.08
        elif 17 <= hour_of_day < 21:  # Peak
            prices[i] = 0.28
        else:  # Mid-peak
            prices[i] = 0.15
    
    return solar, load, prices


def no_storage_baseline(env):
    """
    Baseline with no battery storage - just solar + grid
    """
    obs, _ = env.reset()
    total_cost = 0
    done = False
    
    while not done:
        # No battery action (0 = no charge/discharge)
        obs, reward, terminated, truncated, info = env.step(np.array([0.0]))
        total_cost += info['cost']
        done = terminated or truncated
    
    return total_cost, env.total_grid_import, env.total_solar_used, env.total_solar_generated


def rule_based_controller(env):
    """
    Conservative rule-based controller:
    - ONLY store excess solar in battery (never charge from grid)
    - Discharge during peak hours to offset load
    - Goal: maximize solar self-consumption and reduce peak grid usage
    """
    obs, _ = env.reset()
    total_cost = 0
    done = False
    
    while not done:
        soc, solar, load, hour, day = obs
        price = env.price_data[env.current_step]
        
        # Calculate excess solar and deficit
        excess_solar = solar - load
        
        if excess_solar > 0.1:  
            # Have excess solar - store it in battery
            # This is FREE energy, always store it
            action = min(excess_solar, env.battery_max_power)
        elif price > 0.25:  
            # Peak hours - discharge battery to reduce expensive grid import
            deficit = load - solar  # How much power we need
            available_battery = soc * env.battery_capacity / env.dt
            action = -min(deficit, env.battery_max_power, available_battery)
        else:
            # Mid-peak or off-peak - don't use battery
            # Only use battery for peak shaving, not for arbitrage
            action = 0
        
        # Take action
        obs, reward, terminated, truncated, info = env.step(np.array([action]))
        total_cost += info['cost']
        done = terminated or truncated
    
    return total_cost, env.total_grid_import, env.total_solar_used, env.total_solar_generated


def optimized_rule_based_controller(env):
    """
    Optimized rule-based controller with grid arbitrage:
    1. Always store excess solar (free energy)
    2. Discharge during peak hours
    3. Charge from grid during off-peak if battery is low and peak is coming
       (only if arbitrage profit > efficiency losses)
    """
    obs, _ = env.reset()
    total_cost = 0
    done = False
    
    while not done:
        soc, solar, load, hour, day = obs
        price = env.price_data[env.current_step]
        
        # Calculate excess solar
        excess_solar = solar - load
        
        if excess_solar > 0.1:  
            # Have excess solar - always store it (free energy)
            action = min(excess_solar, env.battery_max_power)
            
        elif price > 0.25:  
            # Peak hours - discharge battery to avoid expensive grid power
            deficit = load - solar
            available_battery = soc * env.battery_capacity / env.dt
            action = -min(deficit, env.battery_max_power, available_battery)
            
        elif price < 0.10 and hour >= 0 and hour < 6:
            # Off-peak hours (midnight to 6am)
            # Charge from grid IF:
            # 1. Battery is low (< 50%)
            # 2. Arbitrage is profitable: off-peak buy + round-trip loss < peak sell
            # Peak price (0.28) - off-peak price (0.08) = 0.20
            # After 90% efficiency: 0.20 * 0.9 = 0.18 profit per kWh
            # This is profitable!
            
            if soc < 0.5:  # Only charge if battery is less than 50%
                # Conservative charging rate
                charge_rate = min(3.0, env.battery_max_power)
                action = charge_rate
            else:
                action = 0
        else:
            # Mid-peak - no action unless there's excess solar
            action = 0
        
        # Take action
        obs, reward, terminated, truncated, info = env.step(np.array([action]))
        total_cost += info['cost']
        done = terminated or truncated
    
    return total_cost, env.total_grid_import, env.total_solar_used, env.total_solar_generated


def run_baseline_experiments(days=30):
    """
    Run baseline experiments and return results
    """
    # Generate data
    samples_per_day = 96  # 15-minute intervals
    solar, load, prices = generate_synthetic_data(days, samples_per_day)
    
    print("="*60)
    print("HOME ENERGY MANAGEMENT BASELINE EXPERIMENTS")
    print("="*60)
    print(f"Simulation Period: {days} days")
    print(f"Time Resolution: 15 minutes ({samples_per_day} steps/day)")
    print(f"Battery: 10 kWh capacity, 5 kW max power, 90% efficiency")
    print(f"Average Daily Solar Generation: {np.mean(solar) * 24:.2f} kWh")
    print(f"Average Daily Load: {np.mean(load) * 24:.2f} kWh")
    print("="*60)
    print()
    
    # Create environment
    env = HomeEnergyEnv(solar, load, prices)
    
    # Run No-Storage Baseline
    print("Running No-Storage Baseline...")
    cost_no_storage, grid_no_storage, solar_used_no_storage, solar_gen_no_storage = no_storage_baseline(env)
    avg_daily_cost_no_storage = cost_no_storage / days
    
    # Run Rule-Based Controller
    print("Running Rule-Based Controller...")
    cost_rule, grid_rule, solar_used_rule, solar_gen_rule = rule_based_controller(env)
    avg_daily_cost_rule = cost_rule / days
    
    # Run Optimized Rule-Based Controller
    print("Running Optimized Rule-Based Controller (with arbitrage)...")
    cost_opt, grid_opt, solar_used_opt, solar_gen_opt = optimized_rule_based_controller(env)
    avg_daily_cost_opt = cost_opt / days
    
    # Calculate metrics
    print("\n" + "="*60)
    print("RESULTS")
    print("="*60)
    
    print("\n1. NO-STORAGE BASELINE:")
    print(f"   Total Cost: ${cost_no_storage:.2f}")
    print(f"   Average Daily Cost: ${avg_daily_cost_no_storage:.2f}")
    print(f"   Total Grid Import: {grid_no_storage:.2f} kWh")
    print(f"   Solar Self-Consumption: {solar_used_no_storage/solar_gen_no_storage*100:.1f}%")
    
    print("\n2. RULE-BASED CONTROLLER:")
    print(f"   Total Cost: ${cost_rule:.2f}")
    print(f"   Average Daily Cost: ${avg_daily_cost_rule:.2f}")
    print(f"   Total Grid Import: {grid_rule:.2f} kWh")
    print(f"   Solar Self-Consumption: {solar_used_rule/solar_gen_rule*100:.1f}%")
    
    print("\n3. OPTIMIZED RULE-BASED CONTROLLER (with Grid Arbitrage):")
    print(f"   Total Cost: ${cost_opt:.2f}")
    print(f"   Average Daily Cost: ${avg_daily_cost_opt:.2f}")
    print(f"   Total Grid Import: {grid_opt:.2f} kWh")
    print(f"   Solar Self-Consumption: {solar_used_opt/solar_gen_opt*100:.1f}%")
    
    if cost_rule < cost_no_storage:
        print("\n4. COMPARISON:")
        cost_reduction = (cost_no_storage - cost_rule) / cost_no_storage * 100
        grid_reduction = (grid_no_storage - grid_rule) / grid_no_storage * 100
        print(f"   Simple Rule-Based vs No-Storage:")
        print(f"     Cost Reduction: {cost_reduction:.1f}%")
        print(f"     Grid Import Reduction: {grid_reduction:.1f}%")
        print(f"     Daily Savings: ${avg_daily_cost_no_storage - avg_daily_cost_rule:.2f}/day")
        
        cost_reduction_opt = (cost_no_storage - cost_opt) / cost_no_storage * 100
        grid_reduction_opt = (grid_no_storage - grid_opt) / grid_no_storage * 100
        print(f"\n   Optimized Rule-Based vs No-Storage:")
        print(f"     Cost Reduction: {cost_reduction_opt:.1f}%")
        print(f"     Grid Import Reduction: {grid_reduction_opt:.1f}%")
        print(f"     Daily Savings: ${avg_daily_cost_no_storage - avg_daily_cost_opt:.2f}/day")
        
        improvement = (cost_rule - cost_opt) / cost_rule * 100
        print(f"\n   Optimized vs Simple Rule-Based:")
        print(f"     Additional Cost Reduction: {improvement:.1f}%")
        print(f"     Additional Daily Savings: ${avg_daily_cost_rule - avg_daily_cost_opt:.2f}/day")
    else:
        print("\n4. COMPARISON:")
        cost_increase = (cost_rule - cost_no_storage) / cost_no_storage * 100
        print(f"   WARNING: Rule-based controller is WORSE than no storage!")
        print(f"   Cost Increase: {cost_increase:.1f}%")
        print(f"   This suggests the controller logic needs improvement.")
    
    print("\n" + "="*60)
    
    # Create visualization
    create_visualizations(env, solar, load, prices, days)
    
    return {
        'no_storage': {
            'total_cost': cost_no_storage,
            'daily_cost': avg_daily_cost_no_storage,
            'grid_import': grid_no_storage
        },
        'rule_based': {
            'total_cost': cost_rule,
            'daily_cost': avg_daily_cost_rule,
            'grid_import': grid_rule
        },
        'optimized': {
            'total_cost': cost_opt,
            'daily_cost': avg_daily_cost_opt,
            'grid_import': grid_opt
        },
        'reduction': (cost_no_storage - cost_rule) / cost_no_storage * 100,
        'reduction_opt': (cost_no_storage - cost_opt) / cost_no_storage * 100
    }


def create_visualizations(env, solar, load, prices, days):
    """
    Create visualizations of the data and controller performance
    """
    # Visualize one week of data
    week_samples = min(96 * 7, len(solar))
    hours = np.arange(week_samples) * 0.25 / 24  # Convert to days
    
    fig, axes = plt.subplots(3, 1, figsize=(12, 10))
    
    # Plot 1: Solar and Load
    axes[0].plot(hours, solar[:week_samples], label='Solar Generation', color='orange', linewidth=2)
    axes[0].plot(hours, load[:week_samples], label='Load', color='blue', linewidth=2)
    axes[0].set_ylabel('Power (kW)')
    axes[0].set_title('Solar Generation and Load Profile (First Week)')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    # Plot 2: Electricity Prices
    axes[1].plot(hours, prices[:week_samples], color='green', linewidth=2)
    axes[1].set_ylabel('Price ($/kWh)')
    axes[1].set_title('Time-of-Use Electricity Pricing')
    axes[1].grid(True, alpha=0.3)
    axes[1].axhline(y=0.08, color='blue', linestyle='--', alpha=0.5, label='Off-peak')
    axes[1].axhline(y=0.15, color='orange', linestyle='--', alpha=0.5, label='Mid-peak')
    axes[1].axhline(y=0.28, color='red', linestyle='--', alpha=0.5, label='Peak')
    axes[1].legend()
    
    # Plot 3: Net Load (Load - Solar)
    net_load = load[:week_samples] - solar[:week_samples]
    axes[2].fill_between(hours, 0, net_load, where=(net_load >= 0), 
                         color='red', alpha=0.3, label='Grid Import Needed')
    axes[2].fill_between(hours, 0, net_load, where=(net_load < 0), 
                         color='green', alpha=0.3, label='Excess Solar')
    axes[2].plot(hours, net_load, color='black', linewidth=1)
    axes[2].axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    axes[2].set_ylabel('Net Load (kW)')
    axes[2].set_xlabel('Time (days)')
    axes[2].set_title('Net Load (Load - Solar)')
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('baseline_analysis.png', dpi=300, bbox_inches='tight')
    print("\nVisualization saved as 'baseline_analysis.png'")
    plt.show()


if __name__ == "__main__":
    # Set random seed for reproducibility
    np.random.seed(42)
    
    # Run experiments
    results = run_baseline_experiments(days=30)
    
    print("\nThese results can be used in your LaTeX report!")
    print("The reported values were based on similar simulations.")