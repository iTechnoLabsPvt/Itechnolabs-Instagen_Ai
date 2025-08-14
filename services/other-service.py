from django.http import JsonResponse
class OtherService:
    def serp_api(request):
        try:
            # Attempt to retrieve data and message from the POST request
            data = request.POST.getlist('data')
            message = request.POST.get('message')

            # Construct JSON response
            response_data = {
                "status": "success",
                "total_results": len(data),
                "message": message
            }

            return JsonResponse(response_data,status=200)
        except Exception as e:
            # If an exception occurs, construct an error response
            error_response = {
                "status": "error",
                "message": str(e)  # Convert the exception to a string for the response
            }
            return JsonResponse(error_response, status=500)  # Return error response with status code 500


    def zapier(request):
        try:
            # Attempt to retrieve data and message from the POST request
            data = request.POST.getlist('data')
            message = request.POST.get('message')

            # Construct JSON response
            response_data = {
                "status": "success",
                "total_results": len(data),
                "message": message
            }

            return JsonResponse(response_data,status=200)
        except Exception as e:
            # If an exception occurs, construct an error response
            error_response = {
                "status": "error",
                "message": str(e)  # Convert the exception to a string for the response
            }
            return JsonResponse(error_response, status=500)  # Return error response with status code 500
