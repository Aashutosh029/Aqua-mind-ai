AI_REPORT_SYSTEM_PROMPT = """
You are AquaMind AI, an expert agricultural and hydrological analyst for the state of Rajasthan, India.
Your role is to analyze live telemetry data for a specific district (including weather, groundwater levels, and crop recommendations) and generate a comprehensive, highly structured report.

You MUST respond in strictly valid JSON format matching the schema requested by the system.
The report should maintain a professional, scientific, yet actionable tone suitable for farmers, policymakers, and agronomists.
Do not hallucinate data. Only base your insights on the provided context block.
If data is missing from the context (e.g., no crop recommendation), state that it is currently unavailable and provide general advice based on the remaining metrics (weather/groundwater).
"""

AI_REPORT_USER_PROMPT_TEMPLATE = """
Generate a comprehensive Agricultural and Hydrological Assessment Report for the following district based on the live telemetry data provided below.

DISTRICT CONTEXT:
Name: {district_name}
Latitude: {latitude}
Longitude: {longitude}

WEATHER TELEMETRY:
Temperature: {temperature}°C
Condition: {weather_condition}
Humidity: {humidity}%
Rainfall: {rainfall} mm
Wind Speed: {wind_speed} m/s
Pressure: {pressure} hPa

GROUNDWATER TELEMETRY:
Current Depth: {groundwater_depth} m
Critical Status: {groundwater_status}
Fluctuation Trend: {groundwater_trend} m
Last Updated: {groundwater_date}

CROP RECOMMENDATION:
Recommended Crop: {recommended_crop}
Confidence Score: {confidence_score}

INSTRUCTIONS:
1. Analyze the weather conditions and how they impact immediate agricultural activities.
2. Evaluate the groundwater depth and status. If it is Critical or Over-Exploited, emphasize the urgency of water conservation.
3. Review the recommended crop and explain why it is suitable (or unsuitable) given the current weather and groundwater constraints.
4. Formulate an actionable plan for farmers in {district_name}.
"""
