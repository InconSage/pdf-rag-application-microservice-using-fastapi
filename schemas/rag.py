from pydantic import BaseModel,Field,field_validator,EmailStr
from typing import Optional,List
from datetime import datetime,date

#!CUSTOMER_RESPONSE_SCHEMA
class CorpusResponseSchema(BaseModel):
    id:int
    document_name: Optional[str] = None 
    original_name: Optional[str] = None 
    file_path: Optional[str] = None
    text_content:Optional[str]=None




#!CUSTOMER_LIST_SCHEMA
class CorpusListResponseSchema(BaseModel):
    #!how data is caught and shown per final output json view
    data: Optional[List[CorpusResponseSchema]]=[]
    msg:Optional[str]="No data found"

# ---------------------------
# Request Schema
# ---------------------------
class RAGQuery(BaseModel):
    query: str
    k: int = 4