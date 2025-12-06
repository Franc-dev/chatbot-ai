"""
Command handling for the chatbot
Processes special commands like help, clear, exit
"""

from dataclasses import dataclass
from typing import Optional, Tuple
from enum import Enum


class CommandType(Enum):
    """Types of commands the chatbot can handle"""
    EXIT = "exit"
    CLEAR = "clear"
    HELP = "help"
    NONE = "none"


@dataclass
class CommandResult:
    """Result of processing a command"""
    is_command: bool
    command_type: CommandType
    response: str
    should_exit: bool = False
    should_clear: bool = False


class CommandHandler:
    """Handles special commands in user input"""
    
    COMMANDS = {
        "exit": CommandType.EXIT,
        "quit": CommandType.EXIT,
        "/exit": CommandType.EXIT,
        "/quit": CommandType.EXIT,
        "clear": CommandType.CLEAR,
        "/clear": CommandType.CLEAR,
        "reset": CommandType.CLEAR,
        "/reset": CommandType.CLEAR,
        "help": CommandType.HELP,
        "/help": CommandType.HELP,
        "?": CommandType.HELP,
    }
    
    HELP_MESSAGE = """
📋 **Available Commands:**

| Command | Description |
|---------|-------------|
| `help` or `?` | Show this help message |
| `clear` or `reset` | Clear conversation history and start fresh |
| `exit` or `quit` | End the conversation |

💡 **Tips:**
- Just type naturally to chat with the AI
- The chatbot remembers your conversation history
- Use `/clear` to start a new topic without previous context
"""
    
    EXIT_MESSAGE = "👋 Goodbye! Thank you for chatting. Have a great day!"
    
    CLEAR_MESSAGE = "🔄 Conversation cleared! Starting fresh. How can I help you?"
    
    @classmethod
    def process(cls, user_input: str) -> CommandResult:
        """
        Process user input and check for commands
        
        Args:
            user_input: The user's input string
            
        Returns:
            CommandResult with command details and response
        """
        # Normalize input
        normalized = user_input.strip().lower()
        
        # Check if it's a command
        command_type = cls.COMMANDS.get(normalized, CommandType.NONE)
        
        if command_type == CommandType.NONE:
            return CommandResult(
                is_command=False,
                command_type=CommandType.NONE,
                response=""
            )
        
        if command_type == CommandType.EXIT:
            return CommandResult(
                is_command=True,
                command_type=CommandType.EXIT,
                response=cls.EXIT_MESSAGE,
                should_exit=True
            )
        
        if command_type == CommandType.CLEAR:
            return CommandResult(
                is_command=True,
                command_type=CommandType.CLEAR,
                response=cls.CLEAR_MESSAGE,
                should_clear=True
            )
        
        if command_type == CommandType.HELP:
            return CommandResult(
                is_command=True,
                command_type=CommandType.HELP,
                response=cls.HELP_MESSAGE
            )
        
        return CommandResult(
            is_command=False,
            command_type=CommandType.NONE,
            response=""
        )
