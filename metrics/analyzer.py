import os
# Note the dot notation for package imports
from .common import get_js_files, extract_tokens, classify_tokens
from .halstead import halstead_metrics
from .information_flow import compute_fan_in_out
from .live_variables import compute_live_vars

def analyze_project(directory):
    """
    Analyzes all files in the given directory and aggregates metrics.
    Takes a single directory path instead of a list.
    """
    all_ops, all_oprs = [], []
    total_live_vars = 0
    total_avg_live_metric = 0
    
    # We will now collect all three values from the info_flow results
    info_flow_values = []
    fan_in_values = []
    fan_out_values = []

    file_count = 0

    files = get_js_files(directory)
    if not files:
        print(f"ℹ️ No source files found in {directory}")
        return None

    for file in files:
        file_count += 1
        try:
            with open(file, 'r', encoding='utf-8', errors='ignore') as f:
                code = f.read()

            # 1. Halstead
            tokens = extract_tokens(file)
            ops, oprs = classify_tokens(tokens)
            all_ops.extend(ops)
            all_oprs.extend(oprs)

            # 2. Live Variables
            lv, avg_lv = compute_live_vars(code)
            total_live_vars += lv
            total_avg_live_metric += avg_lv

            # 3. Information Flow
            # The new function returns a dict like: {'func_name': {'fan_in': 2, 'fan_out': 3, 'information_flow': 36}}
            info_flow_results = compute_fan_in_out(code)
            if info_flow_results:
                for func_data in info_flow_results.values():
                    # Collect all three metrics from each function
                    info_flow_values.append(func_data['information_flow'])
                    fan_in_values.append(func_data['fan_in'])
                    fan_out_values.append(func_data['fan_out'])

        except Exception as e:
            print(f"⚠️ Could not analyze {file}: {e}")

    if file_count == 0:
        return None

    # --- Aggregate and Structure Metrics ---

    halstead_results = halstead_metrics(all_ops, all_oprs)
    avg_live_vars_per_file = total_avg_live_metric / max(1, file_count)

    # --- MODIFICATION ---
    # Calculate averages AND totals for all lists
    # The total function count is the length of any of these lists
    total_function_count = len(info_flow_values)
    
    avg_info_flow = sum(info_flow_values) / max(1, total_function_count)
    
    total_fan_in = sum(fan_in_values)
    avg_fan_in = total_fan_in / max(1, total_function_count)
    
    total_fan_out = sum(fan_out_values)
    avg_fan_out = total_fan_out / max(1, total_function_count)
    # --- END MODIFICATION ---

    return {
        "halstead": halstead_results,
        "info_flow": {
            # --- MODIFICATION ---
            # Add the new total metrics to the dictionary
            "Total Function Count": total_function_count,
            "Total Fan In": total_fan_in,
            "Avg Fan In": avg_fan_in,
            "Total Fan Out": total_fan_out,
            "Avg FanOut": avg_fan_out,
            "Avg Information Flow": avg_info_flow
            # --- END MODIFICATION ---
        },
        "live_vars": {
            "TotalLiveVariables": total_live_vars,
            "AvgLiveVariablesPerFile": avg_live_vars_per_file,
        }
    }

