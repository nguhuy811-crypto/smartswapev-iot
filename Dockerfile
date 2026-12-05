# Stage 1: Build ASP.NET Core (.NET 10) C# solution
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src

COPY SmartSwapEV.sln ./
COPY src/SmartSwapEV.Core/SmartSwapEV.Core.csproj src/SmartSwapEV.Core/
COPY src/SmartSwapEV.HardwareSim/SmartSwapEV.HardwareSim.csproj src/SmartSwapEV.HardwareSim/
COPY src/SmartSwapEV.Web/SmartSwapEV.Web.csproj src/SmartSwapEV.Web/
RUN dotnet restore src/SmartSwapEV.Web/SmartSwapEV.Web.csproj

COPY src/ src/
RUN dotnet publish src/SmartSwapEV.Web/SmartSwapEV.Web.csproj -c Release -o /app/publish --no-restore

# Stage 2: Runtime image
FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS final
WORKDIR /app
COPY --from=build /app/publish ./

ENV PORT=3000 \
    SMARTSWAP_DATA_DIR=/data \
    BLOCK_IOT_PROXY=1

RUN mkdir -p /data
EXPOSE 3000

ENTRYPOINT ["dotnet", "SmartSwapEV.Web.dll"]
