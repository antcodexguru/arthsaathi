"""
Database models for ArthSaathi - Financial Literacy Gamified Platform
Supports offline-first architecture with sync capabilities
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()


class User(db.Model):
    """User model supporting all four user groups"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(120), nullable=False)
    
    # User group: farmer, woman, student, young_adult
    user_group = db.Column(db.String(20), nullable=False)
    
    # Preferred language for voice support
    preferred_language = db.Column(db.String(10), default='en')
    
    # Gamification stats
    xp_total = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    coins = db.Column(db.Integer, default=100)  # In-game currency
    streak_days = db.Column(db.Integer, default=0)
    last_active = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Financial simulation state
    sim_savings = db.Column(db.Float, default=0.0)
    sim_debt = db.Column(db.Float, default=0.0)
    sim_income = db.Column(db.Float, default=0.0)
    sim_expenses = db.Column(db.Float, default=0.0)
    sim_insurance_active = db.Column(db.Boolean, default=False)
    sim_emergency_fund = db.Column(db.Float, default=0.0)
    sim_credit_score = db.Column(db.Integer, default=500)  # 300-900 range
    sim_financial_health = db.Column(db.Integer, default=50)  # 0-100
    
    # Current position in learning journey
    current_chapter = db.Column(db.Integer, default=1)
    current_scenario = db.Column(db.Integer, default=1)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    achievements = db.relationship('UserAchievement', backref='user', lazy=True)
    decisions = db.relationship('UserDecision', backref='user', lazy=True)
    progress = db.relationship('LearningProgress', backref='user', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'display_name': self.display_name,
            'user_group': self.user_group,
            'preferred_language': self.preferred_language,
            'xp_total': self.xp_total,
            'level': self.level,
            'coins': self.coins,
            'streak_days': self.streak_days,
            'sim_state': {
                'savings': self.sim_savings,
                'debt': self.sim_debt,
                'income': self.sim_income,
                'expenses': self.sim_expenses,
                'insurance_active': self.sim_insurance_active,
                'emergency_fund': self.sim_emergency_fund,
                'credit_score': self.sim_credit_score,
                'financial_health': self.sim_financial_health
            },
            'current_chapter': self.current_chapter,
            'current_scenario': self.current_scenario,
            'created_at': self.created_at.isoformat()
        }
    
    def calculate_level(self):
        """Level up every 500 XP with increasing thresholds"""
        thresholds = [0, 500, 1200, 2100, 3200, 4500, 6000, 7800, 9900, 12300, 15000]
        for i, threshold in enumerate(thresholds):
            if self.xp_total < threshold:
                self.level = i
                return
        self.level = len(thresholds)
    
    def update_financial_health(self):
        """Calculate overall financial health score (0-100)"""
        score = 50  # Base score
        
        # Savings ratio impact (+/- 15)
        if self.sim_income > 0:
            savings_ratio = self.sim_savings / (self.sim_income * 12)
            score += min(15, int(savings_ratio * 30))
        
        # Debt impact (-20 to 0)
        if self.sim_income > 0:
            debt_ratio = self.sim_debt / (self.sim_income * 12)
            score -= min(20, int(debt_ratio * 20))
        
        # Emergency fund impact (+15)
        if self.sim_income > 0:
            months_covered = self.sim_emergency_fund / max(self.sim_expenses, 1)
            score += min(15, int(months_covered * 5))
        
        # Insurance impact (+10)
        if self.sim_insurance_active:
            score += 10
        
        # Credit score impact (+10)
        credit_bonus = (self.sim_credit_score - 500) / 40
        score += min(10, max(-10, int(credit_bonus)))
        
        self.sim_financial_health = max(0, min(100, score))


class UserAchievement(db.Model):
    """Tracks unlocked achievements/badges"""
    __tablename__ = 'user_achievements'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    achievement_id = db.Column(db.String(50), nullable=False)
    achievement_name = db.Column(db.String(120), nullable=False)
    achievement_icon = db.Column(db.String(10), default='🏆')
    category = db.Column(db.String(30))  # savings, budgeting, insurance, etc.
    unlocked_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'achievement_id': self.achievement_id,
            'achievement_name': self.achievement_name,
            'achievement_icon': self.achievement_icon,
            'category': self.category,
            'unlocked_at': self.unlocked_at.isoformat()
        }


class UserDecision(db.Model):
    """Records every decision made in simulations for analytics"""
    __tablename__ = 'user_decisions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    scenario_id = db.Column(db.String(50), nullable=False)
    chapter = db.Column(db.Integer, nullable=False)
    choice_made = db.Column(db.String(10), nullable=False)  # A, B, C, D
    xp_earned = db.Column(db.Integer, default=0)
    financial_impact = db.Column(db.Text)  # JSON string of impacts
    was_optimal = db.Column(db.Boolean, default=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'scenario_id': self.scenario_id,
            'chapter': self.chapter,
            'choice_made': self.choice_made,
            'xp_earned': self.xp_earned,
            'financial_impact': json.loads(self.financial_impact) if self.financial_impact else {},
            'was_optimal': self.was_optimal,
            'timestamp': self.timestamp.isoformat()
        }


class LearningProgress(db.Model):
    """Tracks progress through financial themes"""
    __tablename__ = 'learning_progress'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    theme = db.Column(db.String(30), nullable=False)  # budgeting, savings, insurance, etc.
    completion_pct = db.Column(db.Float, default=0.0)
    scenarios_completed = db.Column(db.Integer, default=0)
    scenarios_total = db.Column(db.Integer, default=0)
    best_score = db.Column(db.Integer, default=0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'theme': self.theme,
            'completion_pct': self.completion_pct,
            'scenarios_completed': self.scenarios_completed,
            'scenarios_total': self.scenarios_total,
            'best_score': self.best_score
        }


# Achievement definitions
ACHIEVEMENTS = {
    # Savings achievements
    'first_savings': {'name': 'First Rupee Saved', 'icon': '💰', 'category': 'savings', 'desc': 'Made your first savings decision'},
    'savings_habit': {'name': 'Savings Habit', 'icon': '🐷', 'category': 'savings', 'desc': 'Saved consistently for 3 scenarios'},
    'emergency_ready': {'name': 'Emergency Ready', 'icon': '🛡️', 'category': 'savings', 'desc': 'Built 3 months emergency fund'},
    'golden_saver': {'name': 'Golden Saver', 'icon': '🌟', 'category': 'savings', 'desc': 'Saved over 20% of income'},
    
    # Budgeting achievements
    'budget_beginner': {'name': 'Budget Beginner', 'icon': '📊', 'category': 'budgeting', 'desc': 'Completed first budget scenario'},
    'budget_master': {'name': 'Budget Master', 'icon': '📈', 'category': 'budgeting', 'desc': 'Made 5 optimal budget decisions'},
    'needs_vs_wants': {'name': 'Wise Spender', 'icon': '🎯', 'category': 'budgeting', 'desc': 'Correctly prioritized needs over wants'},
    
    # Insurance achievements
    'risk_aware': {'name': 'Risk Aware', 'icon': '⚠️', 'category': 'insurance', 'desc': 'Learned about insurance basics'},
    'fully_protected': {'name': 'Fully Protected', 'icon': '🏥', 'category': 'insurance', 'desc': 'Activated insurance in simulation'},
    'claim_expert': {'name': 'Claim Expert', 'icon': '📋', 'category': 'insurance', 'desc': 'Successfully handled insurance claim'},
    
    # Digital finance achievements
    'digital_first': {'name': 'Digital First Step', 'icon': '📱', 'category': 'digital', 'desc': 'Completed digital payment scenario'},
    'scam_detector': {'name': 'Scam Detector', 'icon': '🔍', 'category': 'digital', 'desc': 'Identified a financial scam'},
    'cyber_safe': {'name': 'Cyber Safe', 'icon': '🔒', 'category': 'digital', 'desc': 'Made 3 correct digital safety choices'},
    
    # Investment achievements
    'investor_begin': {'name': 'Investor Mindset', 'icon': '📈', 'category': 'investment', 'desc': 'Made first investment decision'},
    'diversified': {'name': 'Diversified Portfolio', 'icon': '🎨', 'category': 'investment', 'desc': 'Learned about diversification'},
    
    # Credit achievements
    'credit_wise': {'name': 'Credit Wise', 'icon': '💳', 'category': 'credit', 'desc': 'Made responsible credit decision'},
    'debt_free': {'name': 'Debt Destroyer', 'icon': '⚡', 'category': 'credit', 'desc': 'Paid off all debt in simulation'},
    'high_credit': {'name': 'Credit Champion', 'icon': '👑', 'category': 'credit', 'desc': 'Reached credit score above 750'},
    
    # General achievements
    'streak_3': {'name': '3-Day Streak', 'icon': '🔥', 'category': 'general', 'desc': 'Played 3 days in a row'},
    'streak_7': {'name': 'Weekly Warrior', 'icon': '🔥', 'category': 'general', 'desc': 'Played 7 days in a row'},
    'level_5': {'name': 'Level 5 Scholar', 'icon': '🎓', 'category': 'general', 'desc': 'Reached level 5'},
    'all_themes': {'name': 'Renaissance Learner', 'icon': '🌈', 'category': 'general', 'desc': 'Explored all financial themes'},
    'first_chapter': {'name': 'Journey Begins', 'icon': '🚀', 'category': 'general', 'desc': 'Completed your first chapter'},
}
