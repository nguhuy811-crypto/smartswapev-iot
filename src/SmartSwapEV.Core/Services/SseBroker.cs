using System.Collections.Concurrent;
using System.Threading.Channels;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Services;

/// <summary>
/// Thread-safe Server-Sent Events (SSE) publish-subscribe broker pushing real-time JSON events.
/// </summary>
public sealed class SseBroker
{
    private readonly ConcurrentDictionary<string, Channel<(string EventType, string PayloadJson)>> _subscribers = new();

    public (string ClientId, ChannelReader<(string EventType, string PayloadJson)> Reader) Subscribe()
    {
        var clientId = Guid.NewGuid().ToString();
        var channel = Channel.CreateBounded<(string EventType, string PayloadJson)>(new BoundedChannelOptions(200)
        {
            FullMode = BoundedChannelFullMode.Wait,
            SingleReader = true,
            SingleWriter = false,
        });
        _subscribers[clientId] = channel;
        return (clientId, channel.Reader);
    }

    public void Unsubscribe(string clientId)
    {
        if (_subscribers.TryRemove(clientId, out var ch))
            ch.Writer.TryComplete();
    }

    public int SubscriberCount() => _subscribers.Count;

    public void Publish(string eventType, object? data)
    {
        var envelope = new Dictionary<string, object?>
        {
            ["event"] = eventType,
            ["data"] = data,
            ["ts"] = CryptoHelper.UtcNowIso(),
        };
        var json = CryptoHelper.JsonSerialize(envelope);

        foreach (var (cid, ch) in _subscribers)
        {
            if (!ch.Writer.TryWrite((eventType, json)))
                Unsubscribe(cid);
        }
    }
}
