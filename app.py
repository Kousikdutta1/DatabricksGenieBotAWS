"""
Databricks Genie Bot for AWS

A simplified chatbot that interacts with Databricks' Genie API without Microsoft Bot Framework.
Designed to run on AWS with direct HTTP endpoints.
"""

import os
import json
import logging
from typing import Dict, Optional
from dotenv import load_dotenv
from aiohttp import web
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.dashboards import GenieAPI
import asyncio
import traceback
from aiohttp.web import Request, Response, json_response
from config import DefaultConfig

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CONFIG = DefaultConfig()

# Initialize Databricks client
workspace_client = WorkspaceClient(
    host=CONFIG.DATABRICKS_HOST, 
    token=CONFIG.DATABRICKS_TOKEN
)
genie_api = GenieAPI(workspace_client.api_client)


async def ask_genie(
    question: str, space_id: str, conversation_id: Optional[str] = None
) -> tuple[str, str]:
    try:
        loop = asyncio.get_running_loop()
        
        # Always start a new conversation for now (you can modify this later)
        initial_message = await loop.run_in_executor(
            None, genie_api.start_conversation_and_wait, space_id, question
        )
        conversation_id = initial_message.conversation_id
           
        query_result = None
        if initial_message.query_result is not None:
            query_result = await loop.run_in_executor(
                None,
                genie_api.get_message_attachment_query_result,
                space_id,
                initial_message.conversation_id,
                initial_message.message_id,
                initial_message.attachments[0].attachment_id,
            )
            
        message_content = await loop.run_in_executor(
            None,
            genie_api.get_message,
            space_id,
            initial_message.conversation_id,
            initial_message.message_id,
        )
        
        if query_result and query_result.statement_response:
            results = await loop.run_in_executor(
                None,
                workspace_client.statement_execution.get_statement,
                query_result.statement_response.statement_id,
            )

            query_description = ""
            for attachment in message_content.attachments:
                if attachment.query and attachment.query.description:
                    query_description = attachment.query.description
                    break

            return (
                json.dumps({
                    "columns": results.manifest.schema.as_dict(),
                    "data": results.result.as_dict(),
                    "query_description": query_description,
                }),
                conversation_id,
            )

        if message_content.attachments:
            for attachment in message_content.attachments:
                if attachment.text and attachment.text.content:
                    return (
                        json.dumps({"message": attachment.text.content}),
                        conversation_id,
                    )

        return json.dumps({"message": message_content.content}), conversation_id
        
    except Exception as e:
        logger.error(f"Error in ask_genie: {str(e)}")
        traceback.print_exc()
        return (
            json.dumps({"error": f"An error occurred while processing your request: {str(e)}"}),
            conversation_id,
        )


def process_query_results(answer_json: Dict) -> str:
    response = ""
    if "query_description" in answer_json and answer_json["query_description"]:
        response += f"## Query Description\n\n{answer_json['query_description']}\n\n"

    if "columns" in answer_json and "data" in answer_json:
        response += "## Query Results\n\n"
        columns = answer_json["columns"]
        data = answer_json["data"]
        if isinstance(columns, dict) and "columns" in columns:
            header = "| " + " | ".join(col["name"] for col in columns["columns"]) + " |"
            separator = "|" + "|".join(["---" for _ in columns["columns"]]) + "|"
            response += header + "\n" + separator + "\n"

            rows = data.get("data_array") or data.get("data") or []
            for row in rows:
                formatted_row = []
                for value, col in zip(row, columns["columns"]):
                    if value is None:
                        formatted_value = "NULL"
                    elif col["type_name"] in ["DECIMAL", "DOUBLE", "FLOAT"]:
                        formatted_value = f"{float(value):,.2f}"
                    elif col["type_name"] in ["INT", "BIGINT", "LONG"]:
                        formatted_value = f"{int(value):,}"
                    else:
                        formatted_value = str(value)
                    formatted_row.append(formatted_value)
                response += "| " + " | ".join(formatted_row) + " |\n"
        else:
            response += f"Unexpected column format: {columns}\n\n"
    elif "message" in answer_json:
        response += f"{answer_json['message']}\n\n"
    else:
        response += "No data available.\n\n"

    return response



# In-memory conversation storage (replace with database in production)
conversation_store: Dict[str, str] = {}


async def chat(request: Request) -> Response:
    """
    Simple chat endpoint that doesn't require Bot Framework
    """
    try:
        # Parse the incoming request
        data = await request.json()
        
        # Extract message and user info
        message = data.get('message', '')
        user_id = data.get('user_id', 'default_user')
        
        if not message:
            return json_response({
                'error': 'No message provided'
            }, status=400)

        logger.info(f"Received message from {user_id}: {message}")
        
        # Get conversation ID for this user
        conversation_id = conversation_store.get(user_id, None)
        
        # Ask Genie
        answer, new_conversation_id = await ask_genie(
            message, CONFIG.DATABRICKS_SPACE_ID, conversation_id
        )
        
        # Store the conversation ID
        if new_conversation_id:
            conversation_store[user_id] = new_conversation_id

        # Process the response
        answer_json = json.loads(answer)
        response_text = process_query_results(answer_json)
        
        logger.info(f"Sending response to {user_id}: {response_text}")
        
        return json_response({
            'response': response_text,
            'conversation_id': new_conversation_id,
            'status': 'success'
        })
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {str(e)}")
        return json_response({
            'error': 'Failed to decode request or response JSON'
        }, status=400)
    except Exception as e:
        logger.error(f"Error processing chat request: {str(e)}")
        traceback.print_exc()
        return json_response({
            'error': 'An error occurred while processing your request'
        }, status=500)


async def health(request: Request) -> Response:
    """Health check endpoint"""
    return json_response({'status': 'healthy'})


def init_func(argv):
    """Initialize the web application"""
    app = web.Application()
    
    # Add routes
    app.router.add_post("/api/chat", chat)  # New simple chat endpoint
    app.router.add_get("/health", health)   # Health check
    
    # Keep the old endpoint if you still need Bot Framework compatibility
    # app.router.add_post("/api/messages", messages)  # Comment this out for now
    
    return app


if __name__ == "__main__":
    app = init_func(None)
    try:
        HOST = "0.0.0.0"
        PORT = getattr(CONFIG, 'PORT', 8000)
        logger.info(f"Starting server on {HOST}:{PORT}")
        web.run_app(app, host=HOST, port=PORT)
    except Exception as error:
        logger.error(f"Failed to start server: {error}")
        raise error