"""
BMI Chat Application - WidgetConfiguration Model

Per-tenant widget appearance, layout, and behavior settings.
"""

from sqlalchemy import Column, String, Boolean, Integer, JSON, ForeignKey

from app.models.base import BaseModel


class WidgetConfiguration(BaseModel):
    __tablename__ = "widget_configurations"

    tenant_id = Column(String, ForeignKey("tenants.id"), nullable=False, index=True)

    name = Column(String(255), nullable=False, default="Default Widget")
    is_active = Column(Boolean, default=True, nullable=False)

    # Appearance
    primary_color = Column(String(7), default="#007bff")
    secondary_color = Column(String(7), default="#6c757d")
    chat_icon_color = Column(String(7), default="#28a745")
    background_color = Column(String(7), default="#ffffff")
    text_color = Column(String(7), default="#212529")

    # Layout
    position = Column(String(20), default="bottom-right")
    chat_width = Column(Integer, default=350)
    chat_height = Column(Integer, default=500)
    border_radius = Column(Integer, default=8)

    # Branding
    logo_url = Column(String(500), nullable=True)
    bot_avatar_url = Column(String(500), nullable=True)
    header_title = Column(String(100), default="Chat Support")
    welcome_message = Column(String, nullable=True)
    placeholder_text = Column(String(255), default="Type your message...")

    # Behavior
    auto_open = Column(Boolean, default=False)
    show_timestamp = Column(Boolean, default=True)
    show_powered_by = Column(Boolean, default=True)
    enable_file_upload = Column(Boolean, default=False)
    enable_feedback = Column(Boolean, default=True)

    # Display rules
    display_rules = Column(JSON, nullable=True)

    def __repr__(self) -> str:
        return f"<WidgetConfiguration(id={self.id}, tenant_id={self.tenant_id}, name={self.name})>"

