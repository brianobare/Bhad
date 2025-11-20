import json
import logging
import subprocess
from typing import Optional, Dict, Any
from pathlib import Path

from solana import Keypair
import json


logger = logging.getLogger(__name__)

class SolanaBlockchainError(Exception):
    """Custom exception for Solana blockchain errors."""
    pass

class SolanaNFTMinter:
    """Mint NFTs (Photo/Music) on Solana blockchain."""

    def __init__(self, network: str = "devnet", bundlr_url: str = "https://node1.bundlr.network"):
        """Initialize Solana NFT minter.
        
        Args:
            network: 'devnet', 'testnet', or 'mainnet-beta'
            bundlr_url: Bundlr storage endpoint for uploading assets
        """
        self.network = network
        self.bundlr_url = bundlr_url
        self.rpc_url = self._get_rpc_url()

    def _get_rpc_url(self) -> str:
        """Get RPC URL for the network."""
        urls = {
            "devnet": "https://api.devnet.solana.com",
            "testnet": "https://api.testnet.solana.com",
            "mainnet-beta": "https://api.mainnet-beta.solana.com",
        }
        return urls.get(self.network, urls["devnet"])

    def mint_nft(
        self,
        asset_path: str,
        name: str,
        description: str,
        content_type: str,
        creator_keypair_path: str,
        is_paid: bool = False,
        price_sol: Optional[float] = None,
        treasury_address: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Mint an NFT on Solana.
        """
        if content_type not in ("photo", "music"):
            raise SolanaBlockchainError("content_type must be 'photo' or 'music'")

        try:
            #Upload asset to Arweave via Bundlr
            asset_uri = self._upload_asset(asset_path)
            logger.info(f"Uploaded asset to {asset_uri}")

            #Create metadata JSON
            metadata = self._create_metadata(
                name=name,
                description=description,
                image_uri=asset_uri,
                content_type=content_type,
                is_paid=is_paid,
                price_sol=price_sol,
            )

            # Upload metadata to Arweave
            metadata_uri = self._upload_metadata(metadata)
            logger.info(f"Uploaded metadata to {metadata_uri}")

            # Mint NFT using Metaplex JS (via Node helper)
            result = self._call_node_mint(
                asset_path=asset_path,
                name=name,
                description=description,
                content_type=content_type,
                keypair_path=creator_keypair_path,
                price_sol=price_sol if is_paid else None,
                treasury=treasury_address,
            )

            return {
                "success": True,
                "mint_address": result.get("mint_address"),
                "transaction_hash": result.get("transaction_hash"),
                "asset_uri": asset_uri,
                "metadata_uri": metadata_uri,
                "message": f"NFT '{name}' minted successfully",
            }

        except Exception as e:
            logger.error(f"Minting failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
            }

    def _upload_asset(self, file_path: str) -> str:
        """Upload asset to Arweave/IPFS. Returns URI."""
        # Placeholder: In production, use Arweave bundler or IPFS
        # For now, return a mock URI
        file_name = Path(file_path).name
        return f"https://arweave.net/mock/{file_name}"
    

    with open("solana-keypair.json", "r") as f:
        secret_key = json.load(f)

    keypair = Keypair.from_secret_key(bytes(secret_key))
    print("Loaded Public Key:", keypair.public_key)

    def _create_metadata(
        self,
        name: str,
        description: str,
        image_uri: str,
        content_type: str,
        is_paid: bool = False,
        price_sol: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Create Metaplex NFT metadata JSON."""
        metadata = {
            "name": name,
            "description": description,
            "image": image_uri,
            "symbol": "BHAD",
            "properties": {
                "files": [
                    {
                        "uri": image_uri,
                        "type": "audio/mpeg" if content_type == "music" else "image/png",
                    }
                ],
                "category": "audio" if content_type == "music" else "image",
                "creators": [
                    {
                        "address": "YOUR_CREATOR_ADDRESS",  # Set dynamically
                        "verified": True,
                        "share": 100,
                    }
                ],
            },
            "seller_fee_basis_points": 500,  # 5% royalties
        }
        if is_paid and price_sol:
            metadata["properties"]["price_sol"] = price_sol
        return metadata

    def _upload_metadata(self, metadata: Dict[str, Any]) -> str:
        """Upload metadata JSON to Arweave. Returns URI."""
        # Placeholder: In production, upload to Arweave/IPFS
        return f"https://arweave.net/mock/{metadata.get('name', 'metadata')}.json"

    def _call_node_mint(
        self,
        asset_path: str,
        name: str,
        description: str,
        content_type: str,
        keypair_path: str,
        price_sol: Optional[float] = None,
        treasury: Optional[str] = None,
    ) -> Dict[str, str]:
        """Call Node helper to execute actual mint on Solana."""
        node_script = Path(__file__).parent / "node_mint" / "mint.js"
        if not node_script.exists():
            logger.warning(f"Node helper not found at {node_script}, returning mock result")
            return {
                "mint_address": "mock_mint_address",
                "transaction_hash": "mock_tx_hash",
            }

        try:
            cmd = [
                "node",
                str(node_script),
                "--asset",
                str(asset_path),
                "--name",
                name,
                "--description",
                description,
                "--type",
                content_type,
                "--paid",
                "true" if price_sol else "false",
                "--keypair",
                str(keypair_path),
                "--env",
                self.network,
            ]
            if price_sol:
                cmd += ["--price", str(price_sol)]
            if treasury:
                cmd += ["--treasury", str(treasury)]

            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if proc.returncode != 0:
                logger.error(f"Node mint failed: {proc.stderr}")
                raise SolanaBlockchainError(f"Node mint error: {proc.stderr}")

            # Parse result from Node script output
            return self._parse_node_output(proc.stdout)

        except subprocess.TimeoutExpired:
            raise SolanaBlockchainError("Node mint timed out after 5 minutes")
        except Exception as e:
            logger.error(f"Error calling node mint: {str(e)}")
            raise

    def _parse_node_output(self, output: str) -> Dict[str, str]:
        """Parse Node helper output to extract mint address and tx hash."""
        # Simple parsing; in production, use structured output (JSON)
        lines = output.strip().split("\n")
        result = {}
        for line in lines:
            if "Minted NFT:" in line:
                result["mint_address"] = line.split(":")[-1].strip()
            elif "Metadata URI:" in line:
                result["metadata_uri"] = line.split(":")[-1].strip()
        return result or {"mint_address": "unknown", "transaction_hash": "unknown"}

    def fetch_nft_info(self, mint_address: str) -> Dict[str, Any]:
        """Fetch NFT info from Solana blockchain by mint address."""
        # Placeholder: Query Solana RPC for NFT metadata
        return {
            "mint_address": mint_address,
            "owner": "unknown",
            "metadata_uri": "https://arweave.net/mock/metadata.json",
        }