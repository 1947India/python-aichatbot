import pandas as pd
import io # Added import for io
from typing import List, Dict, Any, Optional
from fastapi import UploadFile
from app.core.logging import logger
from app.models.item import Item

class FileService:
    async def parse_uploaded_file(self, file: UploadFile) -> List[Item]:
        """
        Parses an uploaded file (CSV, Excel) and extracts item data.
        Assumes the file contains 'ID' and 'Description' columns.
        """
        items: List[Item] = []
        try:
            # Read file content
            contents = await file.read()
            
            # Determine file type and parse accordingly
            if file.filename.endswith('.csv'):
                df = pd.read_csv(io.BytesIO(contents))
            elif file.filename.endswith(('.xls', '.xlsx')):
                df = pd.read_excel(io.BytesIO(contents))
            else:
                logger.error(f"Unsupported file type: {file.filename}")
                raise ValueError("Unsupported file type. Only CSV and Excel files are supported.")

            df = df.fillna('') # Fill NaN values to avoid issues with string operations

            for _, row in df.iterrows():
                item_id = str(row.get('ID', ''))
                description = str(row.get('Description', ''))

                if not item_id or not description:
                    logger.warning(f"Skipping row due to missing ID or Description: {row.to_dict()}")
                    continue

                # Create item with all the new fields
                items.append(Item(
                    id=item_id,
                    description=description,
                    merk_schoen=str(row.get('Merk Schoen', '')),
                    type_schoen=str(row.get('Type Schoen', '')),
                    model_schoen=str(row.get('Model Schoen', '')),
                    kleur_schoen=str(row.get('Kleur Schoen', '')),
                    maat_schoen=str(row.get('Maat Schoen', '')),
                    kruipneus=str(row.get('Met Kruipneus / Zonder Kruipneus', '')),
                    veiligheidsklasse=str(row.get('Veiligheidsklasse', ''))
                ))
            
            logger.info(f"Successfully parsed {len(items)} items from {file.filename}")
            return items

        except Exception as e:
            logger.error(f"Error parsing uploaded file {file.filename}: {e}")
            raise

file_service = FileService()
