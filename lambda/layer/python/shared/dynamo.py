import os
import boto3
from boto3.dynamodb.conditions import Key

TABLE_NAME = os.environ.get('TABLE_NAME', 'WikiEventsTable')

def get_table():
    dynamodb = boto3.resource('dynamodb')
    return dynamodb.Table(TABLE_NAME)

def put_item(item):
    table = get_table()
    table.put_item(Item=item)

def get_item(pk, sk='METADATA'):
    table = get_table()
    response = table.get_item(Key={'pk': pk, 'sk': sk})
    return response.get('Item')

def delete_item(pk, sk='METADATA'):
    table = get_table()
    table.delete_item(Key={'pk': pk, 'sk': sk})

def query_by_pk(pk, sk_prefix=None):
    table = get_table()
    if sk_prefix:
        condition = Key('pk').eq(pk) & Key('sk').begins_with(sk_prefix)
    else:
        condition = Key('pk').eq(pk)
    response = table.query(KeyConditionExpression=condition)
    return response.get('Items', [])

def query_gsi(index_name, pk_attr, pk_value, sk_attr=None, sk_value=None):
    table = get_table()
    if sk_attr and sk_value:
        condition = Key(pk_attr).eq(pk_value) & Key(sk_attr).eq(sk_value)
    else:
        condition = Key(pk_attr).eq(pk_value)
    response = table.query(IndexName=index_name, KeyConditionExpression=condition)
    return response.get('Items', [])
