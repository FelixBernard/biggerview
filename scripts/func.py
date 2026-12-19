import random
import string

def create_post_response(status:str = None, massage:str = None, url:str = None, cookie:str = None) -> dict:
    response = {
            'methods': 'POST',
            'headers': { 
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            },
            'body': {
                'status': '',
                'massage': '',
                'url': '',
                'cookie': ''
            }
        }
    
    body = response['body']
    body['status'] = status
    body['massage'] = massage
    body['url'] = url
    body['cookie'] = cookie
    # print_in_file(f'create_post_response -- status: {response["body"]["status"]} \nmassage: {response["body"]["massage"]}')
    
    return response
    

def generate_confirmation_code(size=6, chars=string.ascii_letters + string.digits) -> str:
    return ''.join(random.choice(chars) for _ in range(size))
