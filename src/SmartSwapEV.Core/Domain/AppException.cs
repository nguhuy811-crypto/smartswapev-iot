namespace SmartSwapEV.Core.Domain;

/// <summary>
/// Domain/service exception mapped directly to an HTTP status code and error code.
/// </summary>
public class AppException : Exception
{
    public int StatusCode { get; }
    public string Code { get; }

    public AppException(string message, int statusCode = 400, string code = "BAD_REQUEST")
        : base(message)
    {
        StatusCode = statusCode;
        Code = code;
    }
}
