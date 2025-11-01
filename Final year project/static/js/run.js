const PROJECT = 'all'; // try 'weurope', 'canada'…
const API_URL = 'https://my-api.plantnet.org/v2/identify/' + PROJECT;


// to make this example work you have to expose your API key and
// authorize your webserver address in "Authorized domains" section
// see https://my.plantnet.org/account/doc#exposekey
const API_KEY = '2b10AgX9LS0oGoIWZeDphXFbqO';

const identify = async () => {
    // 1. Get the file from an input type=file : 
    const fileInput = document.getElementById('file');
    const images = fileInput.files;
    if (images.length === 0) {
        console.error('choose a file');
        return false;
    }

    // 2. Build POST form data
    const form = new FormData();
    for (let i = 0; i < images.length; i += 1) {
        form.append('organs', 'auto');
        form.append('images', images[i]);
    }

    // 3. Add GET URL parameters
    const url = new URL(API_URL);
    url.searchParams.append('include-related-images', 'true'); // try false
    url.searchParams.append('api-key', API_KEY);

    // 4. Send request
    fetch(url.toString(), {
        method: 'POST',
        body: form,
    })
    .then((response) => {
        if (response.ok) {
            response.json()
            .then((r) => {
               
                document.getElementById('common_name').innerHTML = JSON.stringify(r.bestMatch);
                document.getElementById('images').innerHTML = JSON.stringify((r.results[0].score));
                document.getElementById('family').innerHTML = JSON.stringify(r.results[0].species.commonNames[0]);
                let family = document.getElementById('family');
    console.log(JSON.stringify(r.results[0].species.commonNames[0]));
console.log(JSON.stringify(r.results[0].species.commonNames[0]));
sendToBackend(JSON.stringify(r.results[0].species.commonNames[0]));
    
                document.getElementById("img3").src=r.results[0].images[0].url.s;            })

            .catch(console.error);
        } else {
            const resp = `status: ${response.status} (${response.statusText})`;
            document.getElementById('results').innerHTML = resp;
        }
    })
    .catch((error) => {
        console.error(error);
    });
};


const sendToBackend = async (family) => {
    console.log("📤 Sending Family Name to Backend:", family);

    try {
        const response = await fetch('http://127.0.0.1:5000/get_family_details', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ family: family.trim() })  // Ensure proper format
        });

        // Check if response is OK
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(`Server error: ${response.status} ${errorData.error || response.statusText}`);
        }

        const data = await response.json();
        console.log("✅ Response from Flask:", data);

        if (data.details && data.details.length > 0) {
        console.log("Extra data", data.details[0].Diseases);

        document.getElementById('resultContainer').innerHTML = `
            <div class="result-card">
                <h3>Details for ${data.family_name}</h3>
                <p><strong>Medical Uses:</strong> ${data.details[0]["Medical Uses"]?.trim() || "N/A"}</p>
                <p><strong>Diseases:</strong> ${data.details[0]["Disease"] || "N/A"}</p>
                <p><strong>Cure:</strong> ${data.details[0]["Cure"]?.trim() || "N/A"}</p>
            </div>
        `;
    } else {
        document.getElementById('resultContainer').innerHTML = `
            <div class="result-card" style="border-color: red; background-color: #ffeeee;">
                <p style="color: red;">No details found </p>
		</div>`;
	}
    } catch (error) {
        console.error("🚨 Error sending data to backend:", error);
        document.getElementById('family_details').innerHTML = `<p>Error fetching details: ${error.message}</p>`;
    }
};

document.addEventListener('DOMContentLoaded', () => {

    const form = document.getElementById('myform');
    form.addEventListener('submit', (evt) => {
        evt.preventDefault();
        identify();
    });

});
