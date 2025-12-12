"""
AI Reasoning Module for Oracle Performance Monitoring System

This module uses Google Gemini AI to provide intelligent analysis:
- Generate rich explanations for anomalies
- Provide causal reasoning for issues
- Suggest advanced remediation strategies
- Learn from historical patterns
- Generate natural language summaries

Module Usage:
    from ai_reasoning import AIReasoning
    
    ai = AIReasoning()
    
    # Get explanation for anomaly
    explanation = ai.explain_anomaly(
        metric='tablespace_usage',
        current_value=92.5,
        baseline_value=75.0,
        context={'tablespace_name': 'USERS'}
    )
    print(explanation)

Author: Oracle Monitoring System
Date: 2025-12-12
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from config import Config

# Configure logging
logger = logging.getLogger(__name__)


class AIReasoning:
    """
    AI-powered reasoning engine using Google Gemini.
    
    This class provides intelligent analysis and explanations
    for Oracle database anomalies and performance issues using
    generative AI capabilities.
    
    Attributes:
        model: Gemini model instance
        llm_chain: LangChain for structured prompts
    """
    
    def __init__(self):
        """
        Initialize AI Reasoning with Gemini model.
        
        Configures the Gemini API and sets up LangChain
        for structured prompt processing.
        
        Example:
            ai = AIReasoning()
        """
        try:
            # Configure Gemini API
            genai.configure(api_key=Config.GEMINI_API_KEY)
            
            # Initialize LangChain with Gemini
            self.llm = ChatGoogleGenerativeAI(
                model=Config.GEMINI_MODEL,
                google_api_key=Config.GEMINI_API_KEY,
                temperature=0.7,
                convert_system_message_to_human=True
            )
            
            logger.info(f"Initialized AIReasoning with {Config.GEMINI_MODEL}")
            
        except Exception as e:
            logger.error(f"Failed to initialize AI reasoning: {e}")
            raise
    
    def explain_anomaly(self, metric: str, current_value: Any,
                       baseline_value: Any, severity: str,
                       context: Optional[Dict[str, Any]] = None) -> str:
        """
        Generate detailed explanation for an anomaly.
        
        Args:
            metric: Name of the metric (e.g., 'tablespace_usage')
            current_value: Current anomalous value
            baseline_value: Expected baseline value
            severity: Severity level ('info', 'warning', 'critical')
            context: Additional context information
            
        Returns:
            str: Detailed natural language explanation
            
        Example:
            explanation = ai.explain_anomaly(
                'tablespace_usage',
                92.5,
                75.0,
                'warning',
                {'tablespace_name': 'USERS', 'autoextend': 'NO'}
            )
        """
        logger.info(f"Generating AI explanation for {metric} anomaly")
        
        try:
            # Build context string
            context_str = ""
            if context:
                context_str = "\n".join([f"- {k}: {v}" for k, v in context.items()])
            
            # Create detailed prompt
            prompt = f"""
You are an expert Oracle Database Administrator with deep knowledge of database performance, 
troubleshooting, and optimization. Analyze the following database anomaly and provide a 
comprehensive explanation.

ANOMALY DETAILS:
- Metric: {metric}
- Current Value: {current_value}
- Baseline/Expected Value: {baseline_value}
- Severity: {severity.upper()}

ADDITIONAL CONTEXT:
{context_str if context_str else 'None'}

Please provide:
1. A clear explanation of what this anomaly means
2. Potential root causes for this issue
3. The likely impact on database operations and users
4. Recommended immediate actions for the DBA
5. Long-term preventive measures

Keep your response concise but informative, focusing on actionable insights.
Format your response in clear paragraphs with appropriate headings.
"""
            
            # Get AI response
            response = self.llm.invoke(prompt)
            explanation = response.content
            
            logger.info("AI explanation generated successfully")
            return explanation
            
        except Exception as e:
            logger.error(f"Error generating AI explanation: {e}")
            return f"Unable to generate AI explanation: {str(e)}"
    
    def analyze_blocked_sessions(self, blocked_session_data: List[Dict[str, Any]]) -> str:
        """
        Analyze blocked sessions and provide insights.
        
        Args:
            blocked_session_data: List of blocked session records
            
        Returns:
            str: AI-generated analysis and recommendations
            
        Example:
            analysis = ai.analyze_blocked_sessions(blocked_sessions)
        """
        logger.info(f"Analyzing {len(blocked_session_data)} blocked sessions")
        
        if not blocked_session_data:
            return "No blocked sessions detected."
        
        try:
            # Summarize blocked sessions data
            summary = []
            for session in blocked_session_data[:5]:  # Top 5
                summary.append(
                    f"- SID {session.get('blocked_sid')} blocked by {session.get('blocker_sid')} "
                    f"for {session.get('wait_minutes', 0):.1f} minutes. "
                    f"Lock type: {session.get('lock_type', 'Unknown')}"
                )
            
            summary_str = "\n".join(summary)
            
            prompt = f"""
You are an expert Oracle DBA analyzing database blocking issues.

BLOCKING SITUATION:
Total blocked sessions: {len(blocked_session_data)}

TOP BLOCKED SESSIONS:
{summary_str}

Provide:
1. Analysis of the blocking pattern (is this a single blocker or a chain?)
2. Likely causes of the blocking (application design, missing commits, etc.)
3. Immediate actions to resolve the current situation
4. Recommendations to prevent future blocking issues
5. Any red flags or critical concerns

Be specific and actionable in your recommendations.
"""
            
            response = self.llm.invoke(prompt)
            analysis = response.content
            
            logger.info("Blocked sessions analysis completed")
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing blocked sessions: {e}")
            return f"Unable to analyze blocked sessions: {str(e)}"
    
    def analyze_tablespace_trends(self, tablespace_data: List[Dict[str, Any]]) -> str:
        """
        Analyze tablespace usage trends and provide capacity planning advice.
        
        Args:
            tablespace_data: List of tablespace records with usage info
            
        Returns:
            str: AI-generated analysis and recommendations
            
        Example:
            analysis = ai.analyze_tablespace_trends(tablespace_info)
        """
        logger.info(f"Analyzing {len(tablespace_data)} tablespaces")
        
        if not tablespace_data:
            return "No tablespace data available."
        
        try:
            # Summarize critical/warning tablespaces
            critical = [ts for ts in tablespace_data if ts.get('severity') == 'critical']
            warning = [ts for ts in tablespace_data if ts.get('severity') == 'warning']
            
            summary_parts = []
            
            if critical:
                summary_parts.append(f"CRITICAL ({len(critical)} tablespaces):")
                for ts in critical[:3]:
                    summary_parts.append(
                        f"- {ts.get('tablespace_name')}: {ts.get('current_value')} used, "
                        f"autoextend: {ts.get('autoextensible', 'Unknown')}"
                    )
            
            if warning:
                summary_parts.append(f"\nWARNING ({len(warning)} tablespaces):")
                for ts in warning[:3]:
                    summary_parts.append(
                        f"- {ts.get('tablespace_name')}: {ts.get('current_value')} used, "
                        f"autoextend: {ts.get('autoextensible', 'Unknown')}"
                    )
            
            summary_str = "\n".join(summary_parts)
            
            prompt = f"""
You are an expert Oracle DBA specializing in storage management and capacity planning.

TABLESPACE SITUATION:
Total tablespaces monitored: {len(tablespace_data)}
Critical tablespaces: {len(critical)}
Warning tablespaces: {len(warning)}

DETAILS:
{summary_str}

Provide:
1. Assessment of the overall storage health
2. Priority order for addressing tablespace issues
3. Specific SQL commands for immediate remediation
4. Capacity planning recommendations
5. Best practices for tablespace management going forward

Include actual Oracle SQL commands where applicable.
"""
            
            response = self.llm.invoke(prompt)
            analysis = response.content
            
            logger.info("Tablespace trends analysis completed")
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing tablespace trends: {e}")
            return f"Unable to analyze tablespace trends: {str(e)}"
    
    def analyze_connection_patterns(self, connection_data: Dict[str, Any]) -> str:
        """
        Analyze connection usage patterns and provide insights.
        
        Args:
            connection_data: Dictionary with connection statistics
            
        Returns:
            str: AI-generated analysis and recommendations
            
        Example:
            analysis = ai.analyze_connection_patterns(conn_summary)
        """
        logger.info("Analyzing connection patterns")
        
        try:
            usage = connection_data.get('connection_usage_percent', 0)
            total = connection_data.get('total_sessions', 0)
            active = connection_data.get('active_sessions', 0)
            inactive = connection_data.get('inactive_sessions', 0)
            limit = connection_data.get('sessions_limit', 0)
            
            prompt = f"""
You are an expert Oracle DBA analyzing database connection patterns.

CONNECTION STATISTICS:
- Total Sessions: {total}
- Active Sessions: {active}
- Inactive Sessions: {inactive}
- Sessions Limit: {limit}
- Usage: {usage:.1f}%

Provide:
1. Assessment of connection health and usage patterns
2. Analysis of active vs inactive ratio
3. Potential connection leaks or issues
4. Recommendations for connection pool tuning
5. When to increase SESSIONS parameter

Be specific about what the numbers indicate and what actions to take.
"""
            
            response = self.llm.invoke(prompt)
            analysis = response.content
            
            logger.info("Connection patterns analysis completed")
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing connection patterns: {e}")
            return f"Unable to analyze connection patterns: {str(e)}"
    
    def generate_executive_summary(self, all_reports: Dict[str, Any]) -> str:
        """
        Generate executive summary of overall database health.
        
        Args:
            all_reports: Dictionary containing all monitoring reports
            
        Returns:
            str: Executive summary suitable for management
            
        Example:
            summary = ai.generate_executive_summary({
                'blocked_sessions': report1,
                'tablespace': report2,
                'connections': report3
            })
        """
        logger.info("Generating executive summary")
        
        try:
            # Extract key metrics
            blocked_count = 0
            if 'blocked_sessions' in all_reports:
                blocked_count = all_reports['blocked_sessions'].get('summary', {}).get('total_blocked', 0)
            
            critical_tablespaces = 0
            if 'tablespace' in all_reports:
                critical_tablespaces = all_reports['tablespace'].get('summary', {}).get('critical_count', 0)
            
            connection_usage = 0
            if 'connections' in all_reports:
                connection_usage = all_reports['connections'].get('summary', {}).get('connection_usage_percent', 0)
            
            prompt = f"""
You are a Senior Oracle Database Consultant preparing an executive summary for management.

DATABASE HEALTH SNAPSHOT:
- Blocked Sessions: {blocked_count}
- Critical Tablespaces: {critical_tablespaces}
- Connection Usage: {connection_usage:.1f}%

Create a concise executive summary that includes:
1. Overall database health status (Green/Yellow/Red)
2. Top 3 concerns that need attention
3. Business impact of current issues (if any)
4. Recommended actions with priority levels
5. Estimated time to resolve critical issues

Use business-friendly language, avoiding excessive technical jargon.
Keep it under 300 words.
"""
            
            response = self.llm.invoke(prompt)
            summary = response.content
            
            logger.info("Executive summary generated")
            return summary
            
        except Exception as e:
            logger.error(f"Error generating executive summary: {e}")
            return f"Unable to generate executive summary: {str(e)}"
    
    def suggest_remediation_steps(self, anomaly_type: str, 
                                  details: Dict[str, Any]) -> List[str]:
        """
        Generate step-by-step remediation instructions.
        
        Args:
            anomaly_type: Type of anomaly ('blocked_sessions', 'tablespace', etc.)
            details: Specific details about the anomaly
            
        Returns:
            List of remediation steps
            
        Example:
            steps = ai.suggest_remediation_steps('tablespace', {
                'tablespace_name': 'USERS',
                'usage_percent': 92.5
            })
        """
        logger.info(f"Generating remediation steps for {anomaly_type}")
        
        try:
            details_str = "\n".join([f"- {k}: {v}" for k, v in details.items()])
            
            prompt = f"""
You are an expert Oracle DBA creating a step-by-step remediation guide.

ISSUE TYPE: {anomaly_type}

DETAILS:
{details_str}

Provide a numbered list of specific remediation steps, including:
- Exact Oracle SQL commands to run
- Verification steps to confirm the fix
- Precautions and considerations
- Rollback procedures if needed

Format as a clear numbered list.
"""
            
            response = self.llm.invoke(prompt)
            
            # Parse response into list of steps
            steps_text = response.content
            steps = [line.strip() for line in steps_text.split('\n') if line.strip()]
            
            logger.info(f"Generated {len(steps)} remediation steps")
            return steps
            
        except Exception as e:
            logger.error(f"Error generating remediation steps: {e}")
            return [f"Unable to generate remediation steps: {str(e)}"]
    
    def predict_issues(self, historical_data: List[Dict[str, Any]]) -> str:
        """
        Predict potential future issues based on historical trends.
        
        Args:
            historical_data: List of historical metric data points
            
        Returns:
            str: Prediction and recommendations
            
        Example:
            prediction = ai.predict_issues(historical_metrics)
        """
        logger.info("Generating predictive analysis")
        
        try:
            # Summarize trends
            if not historical_data:
                return "Insufficient historical data for prediction."
            
            prompt = f"""
You are an expert Oracle DBA with predictive analytics expertise.

Based on the historical patterns and current trends in the database metrics,
predict potential issues that may occur in the next 24-48 hours.

Historical data points: {len(historical_data)}

Provide:
1. Most likely issues to occur soon
2. Confidence level for each prediction
3. Preventive actions to take now
4. Monitoring points to watch closely

Be realistic and focus on actionable predictions.
"""
            
            response = self.llm.invoke(prompt)
            prediction = response.content
            
            logger.info("Predictive analysis completed")
            return prediction
            
        except Exception as e:
            logger.error(f"Error generating predictions: {e}")
            return f"Unable to generate predictions: {str(e)}"


# Example usage and testing
if __name__ == '__main__':
    print("AI Reasoning Module - Test")
    print("=" * 60)
    
    try:
        # Initialize AI reasoning
        ai = AIReasoning()
        print("\n✅ AI Reasoning initialized with Gemini")
        
        # Test anomaly explanation
        print("\n🤖 Testing anomaly explanation...")
        explanation = ai.explain_anomaly(
            metric='tablespace_usage_USERS',
            current_value='92.5%',
            baseline_value='75.0%',
            severity='warning',
            context={
                'tablespace_name': 'USERS',
                'autoextend': 'NO',
                'free_space_mb': 150
            }
        )
        print("\n" + "=" * 60)
        print("AI EXPLANATION:")
        print("=" * 60)
        print(explanation)
        print("=" * 60)
        
        # Test remediation steps
        print("\n🔧 Testing remediation steps generation...")
        steps = ai.suggest_remediation_steps(
            'tablespace',
            {
                'tablespace_name': 'USERS',
                'usage_percent': 92.5,
                'autoextend': 'NO'
            }
        )
        print("\nREMEDIATION STEPS:")
        for i, step in enumerate(steps[:5], 1):
            print(f"{i}. {step}")
        
        print("\n✅ AI Reasoning test completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
